import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(255), nullable=True)
    email = Column(String(255), unique=True, nullable=True)
    auth_type = Column(String(50), nullable=True)
    is_organiser = Column(Boolean, default=False)
    first_seen = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    spaces_created = relationship("Space", back_populates="creator", cascade="all, delete-orphan")
    memberships = relationship("Membership", back_populates="user", cascade="all, delete-orphan")
    uploaded_images = relationship("Image", back_populates="uploader")
    appearances = relationship("Appearance", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")


class Space(Base):
    __tablename__ = 'spaces'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    password = Column(String(255), nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    creator = relationship("User", back_populates="spaces_created")
    memberships = relationship("Membership", back_populates="space", cascade="all, delete-orphan")
    images = relationship("Image", back_populates="space", cascade="all, delete-orphan")
    appearances = relationship("Appearance", back_populates="space", cascade="all, delete-orphan")


class Membership(Base):
    __tablename__ = 'memberships'

    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    space_id = Column(UUID(as_uuid=True), ForeignKey('spaces.id', ondelete='CASCADE'), primary_key=True)
    status = Column(String(50), default='active')
    joined_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="memberships")
    space = relationship("Space", back_populates="memberships")


class Image(Base):
    __tablename__ = 'images'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    space_id = Column(UUID(as_uuid=True), ForeignKey('spaces.id', ondelete='CASCADE'), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    url = Column(Text, nullable=False)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    space = relationship("Space", back_populates="images")
    uploader = relationship("User", back_populates="uploaded_images")
    appearances = relationship("Appearance", back_populates="image", cascade="all, delete-orphan")


class Appearance(Base):
    __tablename__ = 'appearances'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    face_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    image_id = Column(UUID(as_uuid=True), ForeignKey('images.id', ondelete='CASCADE'), nullable=False, index=True)
    space_id = Column(UUID(as_uuid=True), ForeignKey('spaces.id', ondelete='CASCADE'), nullable=False)
    detected_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="appearances")
    image = relationship("Image", back_populates="appearances")
    space = relationship("Space", back_populates="appearances")


class RefreshToken(Base):
    """
    Refresh tokens DB mein store hote hain taaki:
    - Logout pe revoke kar sako
    - Ek user ke saare tokens invalidate kar sako
    - Rotation implement kar sako (har use pe naya token)
    """
    __tablename__ = 'refresh_tokens'

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    token       = Column(String(512), nullable=False, unique=True, index=True)  # actual token string
    user_id     = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    expires_at  = Column(DateTime(timezone=True), nullable=False)
    revoked     = Column(Boolean, default=False, nullable=False)  # logout pe True
    created_at  = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    user = relationship("User", back_populates="refresh_tokens")
