from datetime import datetime, timezone
import os
import uuid
import cv2
import numpy as np
from qdrant_client.models import  PointStruct, VectorParams, Distance, Filter, FieldCondition, MatchValue, PayloadSchemaType
import logging
from fastapi.concurrency import run_in_threadpool
from dotenv import load_dotenv
from src_face_service.db.pg_models import Image, User, Appearance

load_dotenv()
logger = logging.getLogger(__name__)

import os
async def run_bulk_ai_processing(paths, space_id, face_app, qdrant, db, s3_client, uploaded_by: str = None):
    """
    Worker function that processes images one by one in the background.
    """
    if not qdrant.collection_exists("faces_collection"):
         qdrant.create_collection(
        collection_name="faces_collection",
        vectors_config=VectorParams(size=512, distance=Distance.COSINE),
    )
    
      
    for path in paths:
        try:
            bucket_name = os.getenv("S3_BUCKET_NAME")
            response = s3_client.get_object(Bucket=bucket_name, Key=path)
            content_bytes = response['Body'].read()

            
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






async def upload_photos(face_app, contents : bytes, client, db , fileName:str, space_id:str, storage_path:str, uploaded_by: str = None):
    
    """
      Check if the face embedding exists in the DB or not, 
      if yes then fetch that uid only       OR
        else create new vector and get that id.      
        """
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
    faces = await run_in_threadpool(face_app.get, img)
    if not faces:
         return {"filename": fileName, "status" : "No faces detected"}
    
    try:
        image_id = str(uuid.uuid4())
        bucket_name = os.getenv("S3_BUCKET_NAME")
        public_url = f"s3://{bucket_name}/{storage_path}"
        
        # Save image to PostgreSQL
        new_image = Image(
            id=image_id,
            filename=fileName,
            space_id=space_id,
            url=public_url,
            storage_path=storage_path,
            uploaded_by=uploaded_by
        )
        db.add(new_image)
        
        detected_faces_summary = []
                                      
        for i, face in enumerate(faces):
            new_emb = face.normed_embedding.tolist()
            search_results = client.query_points(
                collection_name="faces_collection",
                query=new_emb,
                query_filter=Filter(
                    must=[FieldCondition(key="space_id", match=MatchValue(value=space_id))]
                ),
                limit=1,
                score_threshold=0.65  
            )
            status = "existing"
            
            if search_results.points:
                print("Quadrant results:", search_results)
                face_id = search_results.points[0].id
                
            
                existing_user = db.query(User).filter(User.id == str(face_id)).first()
                if not existing_user:
                    logger.warning(f"Face {face_id} found in Qdrant but missing in Postgres. Recreating user.")
                    new_face_user = User(
                        id=str(face_id),
                        auth_type="face_biometric"
                    )
                    db.add(new_face_user)
                    
            else:
                face_id = str(uuid.uuid4())
                status = "new"
                client.upsert(
                    collection_name="faces_collection",
                    wait=True,
                    points=[
                        PointStruct(id=face_id, vector=new_emb, payload={"space_id": space_id})
                    ]
                )
                
                # Save new user (face) to PostgreSQL
                new_face_user = User(
                    id=face_id,
                    auth_type="face_biometric"
                )
                db.add(new_face_user)
                
            # Save appearance to PostgreSQL
            new_appearance = Appearance(
                face_id=face_id,
                image_id=image_id,
                space_id=space_id
            )
            db.add(new_appearance)
            
            detected_faces_summary.append({"face_id": face_id, "status": status})
            
        db.commit()
        
        return {
            "image_id": image_id,
            "matches_found": len(detected_faces_summary),
            "details": detected_faces_summary
        }
        
    except Exception as e:
        db.rollback()
        logger.error(f"Error in upload_photos: {str(e)}")
        raise e