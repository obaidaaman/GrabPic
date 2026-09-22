from firebase_admin import firestore
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.utils.settings import settings
from src.models.pg_models import Base  # single canonical Base


def get_db():
    return firestore.client()


# ── SQLAlchemy engine (connects to Supabase Postgres via pooler) ──
engine = create_engine(
    url=settings.DB_CONNECTION,
    pool_pre_ping=True,   # detect and recycle stale connections
    pool_size=5,
    max_overflow=10,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_pg_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()