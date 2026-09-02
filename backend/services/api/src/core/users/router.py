from fastapi import APIRouter, Depends, status, Request
from src.core.users import controller
from src.core.auth import controller as ct
from src.models.models import CreateSpaceModel
from src.core.users.dtos import SpaceResponseSchema, ImagesResponseSchema
from src.utils.db import get_pg_db
from typing import List

user_router = APIRouter(prefix="/users/spaces", tags=["Spaces"])


@user_router.post("/", status_code=status.HTTP_201_CREATED, response_model=SpaceResponseSchema)
def create_space(space_model: CreateSpaceModel, current_user=Depends(ct.is_authenticated), db=Depends(get_pg_db)):
    return controller.create_space(space_model, current_user.id, db)


@user_router.get("/", status_code=status.HTTP_200_OK, response_model=List[SpaceResponseSchema])
def get_spaces(current_user=Depends(ct.is_authenticated), db=Depends(get_pg_db)):
    return controller.get_spaces(current_user.id, db)


@user_router.post("/join", status_code=status.HTTP_200_OK, response_model=SpaceResponseSchema)
def join_space(space_model: CreateSpaceModel, current_user=Depends(ct.is_authenticated), db=Depends(get_pg_db)):
    return controller.join_space(space_model, db, current_user.id)


@user_router.get("/images", status_code=status.HTTP_200_OK, response_model=List[ImagesResponseSchema])
def get_images(space_id: str, request: Request, current_user=Depends(ct.is_authenticated), db=Depends(get_pg_db)):
    return controller.get_images(current_user.id, db, space_id, request.app.state.storage_bucket)