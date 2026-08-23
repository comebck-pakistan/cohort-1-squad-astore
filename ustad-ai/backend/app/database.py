from pathlib import Path
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# backend folder
BASE_DIR = Path(__file__).resolve().parent.parent

SQLITE_DATABASE_URL = f"sqlite:///{BASE_DIR / 'studycoach.db'}"
database_url = os.getenv("DATABASE_URL")
is_render = os.getenv("RENDER", "").lower() == "true"

if not database_url or not database_url.strip():
    if is_render:
        raise RuntimeError("DATABASE_URL is required when running on Render")
    database_url = SQLITE_DATABASE_URL

DATABASE_URL = database_url.strip()

# SQLAlchemy requires the explicit psycopg dialect name. Supabase and other
# hosts commonly expose URLs using the shorter postgres/postgresql schemes.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

IS_SQLITE = DATABASE_URL.startswith("sqlite:")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    echo=True,
)

print("Database backend:", engine.dialect.name)
if IS_SQLITE:
    print("Database Path:", BASE_DIR / "studycoach.db")

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()

def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
