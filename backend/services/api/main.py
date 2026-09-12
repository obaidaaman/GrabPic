import asyncio

from fastapi import FastAPI
from contextlib import asynccontextmanager
import uvicorn
import logging
from src.core.users.router import user_router     
from src.core.auth.router import auth_router     
from src.core.face_recognition.router import file_router    
import boto3
from botocore.client import Config
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance
import os
from dotenv import load_dotenv
from src.utils.db import get_db
import httpx
import psycopg2
from src.models.pg_models import Base
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)
@asynccontextmanager
async def lifespan(app : FastAPI):
    logger.info("Starting up the server")
    try:
        
        conn = psycopg2.connect(
            host=os.getenv("PGHOST"),
            port=os.getenv("PGPORT"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD"),
            dbname=os.getenv("PGDATABASE")
        )
        print("Connected to PostgreSQL database")
        
        app.state.cursor = conn.cursor()
        app.state.conn = conn

      
        from src.utils.db import engine
        from src.models.pg_models import Base
        try:
            Base.metadata.create_all(bind=engine, checkfirst=True)
            
            # Optionally attach the engine to app.state
            app.state.engine = engine
            
            logger.info("PostgreSQL database tables initialized successfully via SQLAlchemy.")
        except Exception as e:
            logger.error(f"Failed to initialize PostgreSQL tables via SQLAlchemy: {e}")
       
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
    #     firebase_admin.initialize_app(cred, {
    #     'storageBucket': os.getenv("STORAGE_BUCKET_NAME") 
    # })
        qdrant_client = QdrantClient(url=os.getenv("QDRANT_HOST"), api_key=os.getenv("QDRANT_API_KEY"))
        if not qdrant_client.collection_exists("faces_collection"):
            qdrant_client.create_collection(
                collection_name="faces_collection"
         , vectors_config=VectorParams(size=512,distance= Distance.COSINE))
        app.state.qdrant_client = qdrant_client
        
        # Initialize Supabase S3 client via boto3
        app.state.s3_client = boto3.client(
            's3',
            endpoint_url=os.getenv("S3_ENDPOINT_URL"),
            aws_access_key_id=os.getenv("S3_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY"),
            region_name=os.getenv("S3_REGION", "us-east-1"),
            config=Config(signature_version='s3v4')
        )
        app.state.http_client = httpx.AsyncClient()
        
        
        try:
            qdrant_client.create_payload_index(
                collection_name="faces_collection",
                field_name="space_id",
                field_schema="keyword"
            )
        except Exception:
            pass
        
    except Exception as e:
        logger.error(f"Failed to load start  server:{str(e)}")
        raise
    yield
    logger.info("Shutting down: Releasing resources...")
    
origins = [
    "*"
]
app = FastAPI(lifespan=lifespan, debug=True)

app.include_router(user_router)
app.include_router(auth_router)
app.include_router(file_router)
app.add_middleware(CORSMiddleware,
    allow_origins= origins,
    allow_methods=["*"],     
    allow_headers=["*"],)


@app.route("/health", methods=["GET", "HEAD"])
def healthy():
    return {"status": "ok", "message": "Server is healthy and running."}

# @app.get("/health-async")

if __name__ == "__main__":
    uvicorn.run(app)