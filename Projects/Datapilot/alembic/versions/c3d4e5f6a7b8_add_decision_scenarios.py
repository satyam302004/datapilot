"""add decision_scenarios table

Revision ID: c3d4e5f6a7b8
Revises: b2a1c3d4e5f6
Create Date: 2026-09-13 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, None] = "b2a1c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "decision_scenarios",
        sa.Column("id", sa.String(length=8), primary_key=True),
        sa.Column("dataset_id", sa.String(length=8), sa.ForeignKey("datasets.id"), nullable=True),
        sa.Column("experiment_id", sa.String(length=8), sa.ForeignKey("experiments.id"), nullable=True),
        sa.Column("scenario_name", sa.String(length=256), nullable=False),
        sa.Column("input_changes", sa.JSON, nullable=True),
        sa.Column("prediction", sa.JSON, nullable=True),
        sa.Column("risk_level", sa.String(length=32), nullable=True),
        sa.Column("risk_score", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_decision_scenarios_dataset_id", "decision_scenarios", ["dataset_id"])
    op.create_index("ix_decision_scenarios_experiment_id", "decision_scenarios", ["experiment_id"])


def downgrade() -> None:
    op.drop_index("ix_decision_scenarios_experiment_id", table_name="decision_scenarios")
    op.drop_index("ix_decision_scenarios_dataset_id", table_name="decision_scenarios")
    op.drop_table("decision_scenarios")
