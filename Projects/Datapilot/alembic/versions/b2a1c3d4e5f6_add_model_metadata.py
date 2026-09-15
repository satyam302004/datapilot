"""add model_metadata table

Revision ID: b2a1c3d4e5f6
Revises: fe41ecf2da7c
Create Date: 2026-09-12 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b2a1c3d4e5f6"
down_revision: Union[str, None] = "fe41ecf2da7c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "model_metadata",
        sa.Column("id", sa.String(length=8), primary_key=True),
        sa.Column("experiment_id", sa.String(length=8), sa.ForeignKey("experiments.id"), nullable=True),
        sa.Column("dataset_id", sa.String(length=8), sa.ForeignKey("datasets.id"), nullable=True),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("problem_type", sa.String(length=32), nullable=True),
        sa.Column("target_column", sa.String(length=256), nullable=True),
        sa.Column("metrics", sa.JSON, nullable=True),
        sa.Column("artifact_path", sa.String(length=1024), nullable=True),
        sa.Column("shap_global_path", sa.String(length=1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_model_metadata_experiment_id", "model_metadata", ["experiment_id"])
    op.create_index("ix_model_metadata_dataset_id", "model_metadata", ["dataset_id"])


def downgrade() -> None:
    op.drop_index("ix_model_metadata_dataset_id", table_name="model_metadata")
    op.drop_index("ix_model_metadata_experiment_id", table_name="model_metadata")
    op.drop_table("model_metadata")
