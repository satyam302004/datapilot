"""widen all id columns from VARCHAR(8) to VARCHAR(12)

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-09-16 03:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5f6a7b8c9d0"
down_revision: Union[str, None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # users.id
    op.alter_column("users", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))

    # datasets
    op.alter_column("datasets", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("datasets", "user_id", existing_type=sa.String(length=8), type_=sa.String(length=12))

    # dataset_versions
    op.alter_column("dataset_versions", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("dataset_versions", "dataset_id", existing_type=sa.String(length=8), type_=sa.String(length=12))

    # experiments
    op.alter_column("experiments", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("experiments", "user_id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("experiments", "dataset_id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("experiments", "model_id", existing_type=sa.String(length=8), type_=sa.String(length=12))

    # model_metadata
    op.alter_column("model_metadata", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("model_metadata", "experiment_id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("model_metadata", "dataset_id", existing_type=sa.String(length=8), type_=sa.String(length=12))

    # decision_scenarios
    op.alter_column("decision_scenarios", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("decision_scenarios", "dataset_id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("decision_scenarios", "experiment_id", existing_type=sa.String(length=8), type_=sa.String(length=12))

    # documents
    op.alter_column("documents", "id", existing_type=sa.String(length=8), type_=sa.String(length=12))
    op.alter_column("documents", "dataset_id", existing_type=sa.String(length=8), type_=sa.String(length=12))


def downgrade() -> None:
    op.alter_column("documents", "dataset_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("documents", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))

    op.alter_column("decision_scenarios", "experiment_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("decision_scenarios", "dataset_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("decision_scenarios", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))

    op.alter_column("model_metadata", "dataset_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("model_metadata", "experiment_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("model_metadata", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))

    op.alter_column("experiments", "model_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("experiments", "dataset_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("experiments", "user_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("experiments", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))

    op.alter_column("dataset_versions", "dataset_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("dataset_versions", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))

    op.alter_column("datasets", "user_id", existing_type=sa.String(length=12), type_=sa.String(length=8))
    op.alter_column("datasets", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))

    op.alter_column("users", "id", existing_type=sa.String(length=12), type_=sa.String(length=8))
