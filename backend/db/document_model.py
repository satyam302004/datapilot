"""
Document Model — SQLAlchemy model for uploaded documents.
"""

from sqlalchemy import Column, String, Integer, DateTime, Index

from backend.db.session import Base
from backend.db.models import _uuid, _now


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(12), primary_key=True, default=_uuid)
    filename = Column(String(512), nullable=False)
    file_path = Column(String(1024), nullable=True)
    content_type = Column(String(64), nullable=True)
    file_size = Column(Integer, nullable=True)
    dataset_id = Column(String(12), nullable=True)
    chunks_count = Column(Integer, nullable=True)
    status = Column(String(32), default="indexed")
    created_at = Column(DateTime(timezone=True), default=_now)

    __table_args__ = (
        Index("ix_documents_dataset_id", "dataset_id"),
    )
