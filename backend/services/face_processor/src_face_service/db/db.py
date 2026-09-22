import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from dotenv import load_dotenv

load_dotenv()

# Use the single DB_CONNECTION string (Supabase Pooler with sslmode=require) just like the API
DATABASE_URL = os.getenv("DB_CONNECTION")

if not DATABASE_URL:
    raise ValueError("DB_CONNECTION is not set in the environment")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_pg_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()