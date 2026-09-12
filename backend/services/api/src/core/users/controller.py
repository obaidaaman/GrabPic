from datetime import timedelta, datetime, timezone
from src.models.models import CreateSpaceModel
from src.models.pg_models import User, Space, Membership, Image, Appearance
from fastapi import HTTPException, status
from pwdlib import PasswordHash
from dotenv import load_dotenv
from src.core.users.dtos import SpaceResponseSchema, ImagesResponseSchema
import logging

load_dotenv()
logger = logging.getLogger(__name__)

password_hash = PasswordHash.recommended()


def get_password_hash(password: str):
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str):
    return password_hash.verify(plain_password, hashed_password)


def create_space(create_space_model: CreateSpaceModel, user_id, db):
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        hashed_password = get_password_hash(create_space_model.space_password)

        space = Space(
            name=create_space_model.space_name,
            password=hashed_password,
            created_by=user_id,
        )
        db.add(space)
        db.flush()  # get space.id before creating membership

        # Check if already a member
        existing = db.query(Membership).filter(
            Membership.user_id == user_id,
            Membership.space_id == space.id
        ).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already a member of the space")

        membership = Membership(
            user_id=user_id,
            space_id=space.id,
            status="active",
        )
        db.add(membership)
        db.commit()
        db.refresh(space)

        return SpaceResponseSchema(
            id=str(space.id),
            name=space.name,
            created_at=space.created_at
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Error creating space")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal Server Error")


def get_spaces(user_doc_id, db):
    try:
        spaces = (
            db.query(Space)
            .join(Membership, Membership.space_id == Space.id)
            .filter(Membership.user_id == user_doc_id)
            .all()
        )

        return [
            SpaceResponseSchema(
                id=str(s.id),
                name=s.name,
                created_at=s.created_at
            )
            for s in spaces
        ]

    except Exception as e:
        logger.exception("Error fetching spaces")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal Server Error")


def join_space(space_model: CreateSpaceModel, db, user_id: str):
    try:
        # Find all spaces with this name, then verify password
        spaces = db.query(Space).filter(Space.name == space_model.space_name).all()

        target_space = None
        for space in spaces:
            if verify_password(space_model.space_password, space.password):
                target_space = space
                break

        if not target_space:
            raise HTTPException(status_code=401, detail="Invalid Credentials")

        # Check if already a member
        existing = db.query(Membership).filter(
            Membership.user_id == user_id,
            Membership.space_id == target_space.id
        ).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already a member of the space")

        membership = Membership(
            user_id=user_id,
            space_id=target_space.id,
            status="active",
        )
        db.add(membership)
        db.commit()

        return SpaceResponseSchema(id=str(target_space.id), name=target_space.name)

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.exception("Error joining space")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal Server Error")


import os
def get_images(user_id, db, space_id, s3_client):
    try:
        # Get image IDs from appearances where this face was detected in this space
        appearances = (
            db.query(Appearance)
            .filter(Appearance.face_id == user_id, Appearance.space_id == space_id)
            .all()
        )

        image_ids = {a.image_id for a in appearances}
        if not image_ids:
            return []

        
        images = db.query(Image).filter(Image.id.in_(image_ids)).all()

        image_urls = []
        for img in images:
            path = img.storage_path
            if not path:
                logger.warning(f"Skipping image {img.id} — missing storage_path")
                continue

            try:
                
                view_url = s3_client.generate_presigned_url(
                    'get_object',
                    Params={
                        'Bucket': os.getenv("S3_BUCKET_NAME"),
                        'Key': path
                    },
                    ExpiresIn=7200
                )

                image_urls.append(ImagesResponseSchema(
                    id=str(img.id),
                    file_name=img.filename,
                    uploaded_at=img.created_at,
                    url=view_url
                ))
            except Exception as e:
                logger.warning(f"Failed to process image {img.id}: {e}")
                continue

        return image_urls

    except Exception as e:
        logger.exception("Error fetching images")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")


def verify_space_acess(space_id: str, user_id: str, db):
    try:
        space = db.query(Space).filter(Space.id == space_id).first()
        if not space:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Space not found")

        # Creator always has access
        if str(space.created_by) == user_id:
            return True

        # Check membership
        membership = db.query(Membership).filter(
            Membership.user_id == user_id,
            Membership.space_id == space_id,
            Membership.status == "active"
        ).first()

        if membership:
            return True

        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access Denied")

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error verifying space access")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal Server Error")
