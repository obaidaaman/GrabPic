# pyrefly: ignore [missing-import]
from src.core.auth.dtos import AuthResponseModel
# pyrefly: ignore [missing-import]
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status, Request, Depends
from src.utils.db import get_pg_db
import httpx
import time
from dotenv import load_dotenv
import os
import logging
import jwt
import uuid
from qdrant_client.models import  PointStruct, VectorParams, Distance
import secrets
from src.models.pg_models import User, RefreshToken
from src.utils.db import SessionLocal

load_dotenv()

logger = logging.getLogger(__name__)

_SECRET_KEY = os.getenv("SECRET_KEY")
_ALGORITHM  = os.getenv("ALGORITHM", "HS256")
 
if not _SECRET_KEY:
    raise RuntimeError("SECRET_KEY environment variable is not set. Cannot start server.")
 

_KNOWN_INSECURE_KEYS = {
    "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7",
    "secret",
    "your-secret-key",
}

 
if _ALGORITHM not in ("HS256", "HS384", "HS512"):
    raise RuntimeError(f"Unsupported ALGORITHM '{_ALGORITHM}'. Use HS256, HS384, or HS512.")

 
def _create_token(user_id: str, is_organiser: bool) -> str:
    
    now = datetime.now(timezone.utc)
    payload = {
        "_id":  user_id,
        "iat":  now,
        "exp":  now + timedelta(minutes=15),
    }
    return jwt.encode(payload, _SECRET_KEY, algorithm=_ALGORITHM)


def _create_refresh_token(user_id: str, db: SessionLocal) -> str:
  
    raw_token = secrets.token_urlsafe(64)  # random secure string
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    record = RefreshToken(
        token=raw_token,
        user_id=user_id,
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()
    return raw_token


def _issue_tokens(user_id: str, is_organiser: bool, db: SessionLocal) -> dict:
   # Caller Function 
  
    access_token  = _create_token(user_id, is_organiser)
    refresh_token = _create_refresh_token(user_id, db)
    return {
        "access_token":  access_token,
        "refresh_token": refresh_token,
        "token_type":    "bearer",
    }


def refresh_access_token(refresh_token: str, db: SessionLocal) -> dict:
    """
   
   We will check if token in DB and not revoke,
   refresh then we will create new.
    """
    record = db.query(RefreshToken).filter(
        RefreshToken.token == refresh_token
    ).first()

    if not record:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Refresh token not found.")

    if record.revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Refresh token has been revoked.")

    if record.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Refresh token has expired. Please log in again.")

    user_id = str(record.user_id)

    # ----- Token Rotation -----
    # Purana token revoke karo, naya banao
    # (Security best practice — ek token ek hi baar use ho)
    record.revoked = True
    new_refresh = secrets.token_urlsafe(64)
    new_record  = RefreshToken(
        token=new_refresh,
        user_id=user_id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(new_record)
    db.commit()

    new_access = _create_token(user_id, is_organiser=False)
    return {
        "access_token":  new_access,
        "refresh_token": new_refresh,
        "token_type":    "bearer",
    }


def revoke_all_tokens(user_id: str, db: SessionLocal):
    """Logout — is user ke saare active refresh tokens revoke karo."""
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id,
        RefreshToken.revoked == False
    ).update({"revoked": True})
    db.commit()

 
def _decode_token(raw_token: str) -> dict:

    try:
        return jwt.decode(raw_token, _SECRET_KEY, algorithms=[_ALGORITHM])
 
    except jwt.ExpiredSignatureError:
       
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please re-authenticate.",
        )
 
    except jwt.InvalidSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token signature is invalid.",
        )
 
    except jwt.DecodeError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token is malformed.",
        )
 
    except jwt.InvalidAlgorithmError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token algorithm mismatch.",
        )
 
    except jwt.PyJWTError as e:
    
        logger.warning("JWT validation failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token.",
        )
# password_hash = PasswordHash.recommended()

# def get_password_hash(password:str) -> str:
#     return password_hash.hash(password)


# def verify_password(plain_password, hashed_password):
#     return password_hash.verify(plain_password, hashed_password)








async def face_auth_portal(contents: bytes, db : SessionLocal, client, httpx_client):

    try:

        try:
            start = time.time()

            response = await httpx_client.post(
                os.getenv("MODEL_MICRO_SERVICE_URL"),
                content=contents,
                headers={"Content-Type": "application/octet-stream"},
                timeout=httpx.Timeout(30.0, read=60.0)
            )

            response.raise_for_status()

            logger.info(f"ML response time: {time.time() - start:.2f}s")

        except httpx.ReadTimeout:
            logger.error("ML service timeout")
            raise HTTPException(status_code=504, detail="Face processing timeout")

        except httpx.HTTPStatusError as e:
            logger.error(f"ML service HTTP error: {e.response.text}")
            raise HTTPException(status_code=502, detail="ML service failed")

        except Exception as e:
            logger.exception("Unexpected error during ML call")
            raise HTTPException(status_code=500, detail="Internal ML error")


        try:
            data = response.json()
        except Exception:
            logger.error("Invalid JSON from ML service")
            raise HTTPException(status_code=502, detail="Invalid ML response")

        if not data.get("embedding"):
            raise HTTPException(status_code=400, detail="No faces detected")

        new_emb = data["embedding"]

      
        try:
            if not client.collection_exists("faces_collection"):
                client.create_collection(
                    collection_name="faces_collection",
                    vectors_config=VectorParams(size=512, distance=Distance.COSINE),
                )
        except Exception:
            logger.exception("Qdrant collection error")
            raise HTTPException(status_code=500, detail="Vector DB error")

       
        try:
            search_results = client.query_points(
                collection_name="faces_collection",
                query=new_emb,
                limit=1,
                score_threshold=0.65
            )
        except Exception:
            logger.exception("Qdrant search failed")
            raise HTTPException(status_code=500, detail="Search failed")

    
        user_id = None
        is_new_user = False
        isOrganiser = False

        if search_results.points:
            try:
                user_id = search_results.points[0].id
                logger.info(f"Face matched — existing user: {user_id}")

                user_doc = db.query(User).filter(User.id == user_id).first()

                if user_doc:
                    isOrganiser = user_doc.is_organiser

            except Exception:
                logger.exception("Database read error")
                raise HTTPException(status_code=500, detail="User fetch failed")

        else:
            try:
                is_new_user = True
                user_id = str(uuid.uuid4())
                userModel = User(
                    id=user_id,          
                    auth_type="face_biometric",
                )
                db.add(userModel)
                db.commit()
                db.refresh(userModel)  
            
                client.upsert(
                    collection_name="faces_collection",
                    wait=True,
                    points=[
                        PointStruct(
                            id=user_id,
                            vector=new_emb,
                            payload={"created_at": str(datetime.now())}
                        )
                    ]
                )

                # db.collection("users").document(user_id).set({
                #     "face_id": user_id,
                #     "auth_type": "face_biometric",
                    
                #     "first_seen": datetime.now(timezone.utc),
                # })


                logger.info(f"New user created: {user_id}")

            except Exception:
                db.rollback()  #
                logger.exception("User creation failed")
                raise HTTPException(status_code=500, detail="User creation failed")

        try:
            tokens = _issue_tokens(user_id, isOrganiser, db) 
        except Exception:
            logger.exception("Token generation failed")
            raise HTTPException(status_code=500, detail="Auth token failed")

        return AuthResponseModel(
            id=user_id,
            token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            message="Login successful" if not is_new_user else "Account created and logged in",
            is_new_user=is_new_user
        )

    except HTTPException:
        raise
    except Exception:
     
        logger.exception("Unhandled error in face_auth_portal")
        raise HTTPException(status_code=500, detail="Unexpected server error")
    
def is_authenticated(request: Request, db: SessionLocal = Depends(get_pg_db)) -> AuthResponseModel:
    
    auth_header = request.headers.get("authorization")
    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header.",
        )
 
   
    parts = auth_header.split(" ")
    if len(parts) != 2 or parts[0].lower() != "bearer":
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header must be in the format: Bearer <token>",
        )
 
    raw_token = parts[1]
    data = _decode_token(raw_token)   
 
    user_id = data.get("_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is missing user ID.",
        )
 
    user_doc = db.query(User).filter(User.id == user_id).first()
 
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )
 
    return AuthResponseModel(
        id=str(user_doc.id),
        username=user_doc.username or "",
        email=user_doc.email or "",
        is_profile_complete=bool(user_doc.username and user_doc.email),
        message="Authenticated",
        is_new_user=not bool(user_doc.username),
    )