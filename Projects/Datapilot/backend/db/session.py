"""
DataPilot AI — Database Session
SQLAlchemy engine, session, and Base.
"""

import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.exc import OperationalError

from backend.config import settings

logger = logging.getLogger(__name__)

# Try PostgreSQL first; fall back to SQLite if unavailable
try:
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    SessionLocal = sessionmaker(bind=engine)
    logger.info("PostgreSQL connected successfully.")
except (OperationalError, Exception) as e:
    logger.warning(f"PostgreSQL unavailable ({e}). Falling back to SQLite.")
    engine = create_engine("sqlite:///datapilot_fallback.db", connect_args={"check_same_thread": False})
    SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency — yields a DB session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
