from src.utils.db import get_pg_db
from fastapi import APIRouter, status, Request, File, UploadFile, Depends
from pydantic import BaseModel
from src.core.auth import controller
from src.core.auth.dtos import AuthResponseModel


auth_router = APIRouter(prefix="/auth", tags=["Auth"])


@auth_router.post("/face", status_code=status.HTTP_200_OK, response_model=AuthResponseModel)
async def face_auth(requests: Request, file: UploadFile = File(...), db=Depends(get_pg_db)):
    contents = file.file.read()
    return await controller.face_auth_portal(
        contents, db, requests.app.state.qdrant_client, requests.app.state.http_client
    )


@auth_router.post("/upload", status_code=status.HTTP_201_CREATED)
async def test_embedding(file: UploadFile = File(...)):
    contents = file.file.read()
    return await controller.face_auth_micro_service(contents)


# ---------- Refresh Token Models ----------
class RefreshRequest(BaseModel):
    refresh_token: str


# ---------- /refresh endpoint ----------
@auth_router.post("/refresh", status_code=status.HTTP_200_OK)
def refresh(body: RefreshRequest, db=Depends(get_pg_db)):
    """
    Client bhejta hai: { "refresh_token": "..." }
    Server deta hai:   { "access_token": "...", "refresh_token": "..." }

    Old refresh token revoke ho jaata hai, naya milta hai (rotation).
    """
    return controller.refresh_access_token(body.refresh_token, db)


# ---------- /logout endpoint ----------
@auth_router.post("/logout", status_code=status.HTTP_200_OK)
def logout(current_user=Depends(controller.is_authenticated), db=Depends(get_pg_db)):
    """
    Is user ke saare refresh tokens revoke kar do.
    Access token khud expire ho jaayega (15 min mein).
    """
    controller.revoke_all_tokens(str(current_user.id), db)
    return {"message": "Logged out successfully."}
