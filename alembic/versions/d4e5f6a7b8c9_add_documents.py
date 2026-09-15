"""add documents table

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-09-14 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.String(length=8), primary_key=True),
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("file_path", sa.String(length=1024), nullable=True),
        sa.Column("content_type", sa.String(length=64), nullable=True),
        sa.Column("file_size", sa.Integer, nullable=True),
        sa.Column("dataset_id", sa.String(length=8), nullable=True),
        sa.Column("chunks_count", sa.Integer, nullable=True),
        sa.Column("status", sa.String(length=32), server_default="indexed"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_dataset_id", "documents", ["dataset_id"])


def downgrade() -> None:
    op.drop_index("ix_documents_dataset_id", table_name="documents")
    op.drop_table("documents")
