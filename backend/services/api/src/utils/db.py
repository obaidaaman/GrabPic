import os
from dotenv import load_dotenv
from firebase_admin import firestore
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.utils.settings import settings
from src.models.pg_models import Base  # single canonical Base




def get_db():
    return firestore.client()


def _build_pg_url() -> str:
    user = os.getenv("PGUSER")
    password = os.getenv("PGPASSWORD")
    host = os.getenv("PGHOST")
    port = os.getenv("PGPORT")
    db = os.getenv("PGDATABASE")
    if not all([user, password, host, port, db]):
        raise RuntimeError(
            "Missing one or more PostgreSQL env vars: "
            "PGUSER, PGPASSWORD, PGHOST, PGPORT, PGDATABASE"
        )
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


engine = create_engine(url = settings.DB_CONNECTION, echo=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_pg_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()