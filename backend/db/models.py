"""
DataPilot AI — SQLAlchemy Models
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime, ForeignKey, Index, JSON
)
from sqlalchemy.orm import relationship

from backend.db.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())[:12]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(12), primary_key=True, default=_uuid)
    username = Column(String(64), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now)

    datasets = relationship("Dataset", back_populates="user")
    experiments = relationship("Experiment", back_populates="user")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(12), primary_key=True, default=_uuid)
    user_id = Column(String(12), ForeignKey("users.id"), nullable=True)
    name = Column(String(256), nullable=False)
    file_path = Column(String(1024), nullable=True)
    file_name = Column(String(256), nullable=True)
    file_size = Column(Integer, nullable=True)
    file_type = Column(String(32), nullable=True)
    row_count = Column(Integer, nullable=True)
    column_count = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    quality_score = Column(Float, nullable=True)
    status = Column(String(32), default="active")
    meta = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    user = relationship("User", back_populates="datasets")
    versions = relationship("DatasetVersion", back_populates="dataset", order_by="DatasetVersion.version_number")
    experiments = relationship("Experiment", back_populates="dataset")

    __table_args__ = (
        Index("ix_datasets_user_id", "user_id"),
        Index("ix_datasets_status", "status"),
    )


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"

    id = Column(String(12), primary_key=True, default=_uuid)
    dataset_id = Column(String(12), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, nullable=False)
    file_path = Column(String(1024), nullable=True)
    row_count = Column(Integer, nullable=True)
    column_count = Column(Integer, nullable=True)
    change_description = Column(Text, nullable=True)
    pipeline_snapshot = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now)

    dataset = relationship("Dataset", back_populates="versions")

    __table_args__ = (
        Index("ix_dataset_versions_dataset_id", "dataset_id"),
    )


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String(12), primary_key=True, default=_uuid)
    user_id = Column(String(12), ForeignKey("users.id"), nullable=True)
    dataset_id = Column(String(12), ForeignKey("datasets.id"), nullable=True)
    model_id = Column(String(12), nullable=True)
    dataset_name = Column(String(256), nullable=True)
    model_type = Column(String(64), nullable=False)
    problem_type = Column(String(32), nullable=True)
    metrics = Column(JSON, nullable=True)
    params = Column(JSON, nullable=True)
    feature_columns = Column(JSON, nullable=True)
    target_column = Column(String(256), nullable=True)
    tags = Column(JSON, default=list)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now)

    user = relationship("User", back_populates="experiments")
    dataset = relationship("Dataset", back_populates="experiments")

    __table_args__ = (
        Index("ix_experiments_dataset_id", "dataset_id"),
        Index("ix_experiments_user_id", "user_id"),
        Index("ix_experiments_model_type", "model_type"),
    )


class ModelMetadata(Base):
    __tablename__ = "model_metadata"

    id = Column(String(12), primary_key=True, default=_uuid)
    experiment_id = Column(String(12), ForeignKey("experiments.id"), nullable=True)
    dataset_id = Column(String(12), ForeignKey("datasets.id"), nullable=True)
    model_name = Column(String(128), nullable=False)
    problem_type = Column(String(32), nullable=True)
    target_column = Column(String(256), nullable=True)
    metrics = Column(JSON, nullable=True)
    artifact_path = Column(String(1024), nullable=True)
    shap_global_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now)

    __table_args__ = (
        Index("ix_model_metadata_experiment_id", "experiment_id"),
        Index("ix_model_metadata_dataset_id", "dataset_id"),
    )


class DecisionScenario(Base):
    __tablename__ = "decision_scenarios"

    id = Column(String(12), primary_key=True, default=_uuid)
    dataset_id = Column(String(12), ForeignKey("datasets.id"), nullable=True)
    experiment_id = Column(String(12), ForeignKey("experiments.id"), nullable=True)
    scenario_name = Column(String(256), nullable=False)
    input_changes = Column(JSON, nullable=True)
    prediction = Column(JSON, nullable=True)
    risk_level = Column(String(32), nullable=True)
    risk_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now)

    __table_args__ = (
        Index("ix_decision_scenarios_dataset_id", "dataset_id"),
        Index("ix_decision_scenarios_experiment_id", "experiment_id"),
    )
