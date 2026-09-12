from fastapi import  APIRouter,status, Request, Depends
from typing import List
from .controller import  get_signed_urls,call_face_embedding_service
from src.models.models import UploadRequestModel, FaceEmbeddingRequestModel
from src.core.users.controller import verify_space_acess
from src.core.auth.controller import is_authenticated
from src.utils.db import get_pg_db

file_router = APIRouter(prefix="/files", tags=["Files"])

@file_router.post("/url", status_code=status.HTTP_200_OK)
async def get_presigned_url(request: Request, data: UploadRequestModel, current_user=Depends(is_authenticated), db=Depends(get_pg_db)):
    s3_client = request.app.state.s3_client
    verify_space_acess(data.space_id, current_user.id, db)
    return await get_signed_urls(data.fileName, data.space_id, s3_client)
    

    

@file_router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_files(requests: Request, data: FaceEmbeddingRequestModel, current_user = Depends(is_authenticated)):

    

    result = await call_face_embedding_service(
        data.storagePaths,
        data.space_id,
        str(current_user.id)
    )
   

    return result

from .controller import get_signed_urls, call_face_embedding_service, get_job_status

@file_router.get("/status", status_code=status.HTTP_200_OK)
async def job_status(request: Request, job_id : str, current_user = Depends(is_authenticated)):
    """
    Returns the status of the Background Job performed 
    Args: 
    job_id : id of the job being performed
    request : Request parameter to authenticate user 
    """
    status_str = await get_job_status(job_id)
    return {
        "job_id" : job_id,
        "status" : status_str
    }   