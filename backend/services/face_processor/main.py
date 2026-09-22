from fastapi import FastAPI
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from insightface.app import FaceAnalysis
import logging
import uvicorn
from src_face_service.route.router import face_router
from qdrant_client import QdrantClient
import boto3
from botocore.client import Config
import os
load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logging = logging.getLogger(__name__)
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        logging.info("Starting up the application...")
        face_app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
        face_app.prepare(ctx_id=0, det_size=(640,640))

    #     cred_dict= {
    #        "type": os.getenv("FirebaseType"),
    #        "project_id": os.getenv("project_id"),
    #        "private_key_id": os.getenv("private_key_id"),
    #        "private_key": os.getenv("private_key"),
    #        "client_email": os.getenv("client_email"),
    #        "client_id": os.getenv("client_id"),
    #        "auth_uri": os.getenv("auth_uri"),
    #        "token_uri": os.getenv("token_uri"),
    #        "auth_provider_x509_cert_url": os.getenv("auth_provider_x509_cert_url"),
    #        "client_x509_cert_url": os.getenv("client_x509_cert_url"),
    #        "universe_domain": os.getenv("universe_domain")
    #    }
    #     cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
    #     cred = credentials.Certificate(cred_dict)
        # Initialize Supabase S3 client via boto3
        app.state.s3_client = boto3.client(
            's3',
            endpoint_url=os.getenv("S3_ENDPOINT_URL"),
            aws_access_key_id=os.getenv("S3_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY"),
            region_name=os.getenv("S3_REGION", "us-east-1"),
            config=Config(signature_version='s3v4')
        )

        app.state.face_app = face_app
        app.state.qdrant_client = QdrantClient(url=os.getenv("QDRANT_HOST"), api_key=os.getenv("QDRANT_API_KEY"))
        logging.info("Application startup complete.")
    except Exception as e:
        logging.error(f"Error during application startup: {e}")
        raise
    yield
    logging.info("Shutting down the application...")
    pass


app = FastAPI(lifespan=lifespan)

app.include_router(face_router)


if __name__ == "__main__":
    uvicorn.run(app,port=8001)