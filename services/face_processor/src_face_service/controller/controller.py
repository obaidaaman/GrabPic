from datetime import datetime, timezone
import os
import uuid
import cv2
from google.cloud import firestore
import numpy as np
from qdrant_client.models import PointStruct, VectorParams, Distance, Filter, FieldCondition, MatchValue, PayloadSchemaType
import logging
from fastapi.concurrency import run_in_threadpool
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

async def run_bulk_ai_processing(paths, space_id, face_app, qdrant, db, bucket, uploaded_by: str = None):
    """
    Worker function that processes images one by one in the background.
    """
    # 1. Safely check if collection exists
    collection_exists = await run_in_threadpool(qdrant.collection_exists, "faces_collection")
    
    if not collection_exists:
        logger.info("Creating faces_collection in Qdrant...")
        await run_in_threadpool(
            qdrant.create_collection,
            collection_name="faces_collection",
            vectors_config=VectorParams(size=512, distance=Distance.COSINE)
        )
        

    try:
        await run_in_threadpool(
            qdrant.create_payload_index,
            collection_name="faces_collection",
            field_name="space_id",
            field_schema=PayloadSchemaType.KEYWORD,
            wait=True
        )
    except Exception as e:

        pass
      
    for path in paths:
        try:
            blob = bucket.blob(path)
            # Use threadpool for blocking network download
            content_bytes = await run_in_threadpool(blob.download_as_bytes)
            
            await upload_photos(
                face_app=face_app,
                contents=content_bytes,
                client=qdrant,
                db=db,
                fileName=path.split("/")[-1],
                space_id=space_id,
                storage_path=path,
                uploaded_by=uploaded_by
            )
            logger.info(f"Background: Processed {path}")
            
        except Exception as e:
            logger.error(f"Background Error processing {path}: {str(e)}")


async def upload_photos(face_app, contents: bytes, client, db, fileName: str, space_id: str, storage_path: str, uploaded_by: str = None):
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
    faces = await run_in_threadpool(face_app.get, img)
    if not faces:
         return {"filename": fileName, "status": "No faces detected"}
    
    image_id = str(uuid.uuid4())
    bucket_name = os.getenv("STORAGE_BUCKET_NAME")
    public_url = f"https://storage.googleapis.com/{bucket_name}/{storage_path}"
    
    image_ref = db.collection("images").document(image_id)
    
    # Use threadpool for Firestore upload
    await run_in_threadpool(image_ref.set, {
        "filename": fileName,
        "space_id": space_id,
        "url": public_url,
        "storage_path": storage_path,
        "uploaded_by": uploaded_by,
        "created_at": firestore.SERVER_TIMESTAMP
    })
    
    detected_faces_summary = []
                                  
    for i, face in enumerate(faces):
        new_emb = face.normed_embedding.tolist()
        
        # Use threadpool for Qdrant query
        search_results = await run_in_threadpool(
            client.query_points,
            collection_name="faces_collection",
            query=new_emb,
            query_filter=Filter(
                must=[FieldCondition(key="space_id", match=MatchValue(value=space_id))]
            ),
            limit=1,
            score_threshold=0.48  # Lowered slightly so returning users are correctly matched
        )
        
        status = "existing"
        if search_results.points:
            logger.info(f"Quadrant match found: {search_results.points[0].id}")
            face_id = search_results.points[0].id
             
        else:
            face_id = str(uuid.uuid4())
            status = "new"
            
            # Use threadpool for Qdrant upsert
            await run_in_threadpool(
                client.upsert,
                collection_name="faces_collection",
                wait=True,
                points=[PointStruct(id=face_id, vector=new_emb, payload={"space_id": space_id})]
            )
            
            # Use threadpool for Firestore + merge=True to PREVENT DELETING OTHER FIELDS!
            user_ref = db.collection("users").document(face_id)
            await run_in_threadpool(
                user_ref.set, {
                    "face_id": face_id,
                    "first_seen": datetime.now(timezone.utc),
                    "space_id": space_id
                },
                merge=True  # <-- This saves your database from data loss
            )
            
        # Linking face_id to image_id
        await run_in_threadpool(db.collection("appearances").add, {
            "face_id": face_id,
            "image_id": image_id,
            "space_id": space_id,
            "detected_at": datetime.now(timezone.utc)
        })
        
        detected_faces_summary.append({"face_id": face_id, "status": status})   
        
    return {
        "image_id": image_id,
        "matches_found": len(detected_faces_summary),
        "details": detected_faces_summary
    }