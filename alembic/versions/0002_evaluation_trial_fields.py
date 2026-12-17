"""Add Phase 4 trial fields (session_id, outcome, memory_retrieved) to evaluation_runs.

Revision ID: 0002_evaluation_trial_fields
Revises: 0001_initial_schema
Create Date: 2026-12-17
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_evaluation_trial_fields"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("evaluation_runs") as batch_op:
        batch_op.add_column(sa.Column("session_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("outcome", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("memory_retrieved", sa.Boolean(), nullable=True))
        batch_op.create_index(
            op.f("ix_evaluation_runs_session_id"), ["session_id"], unique=False
        )
        batch_op.create_foreign_key(
            op.f("fk_evaluation_runs_session_id_sessions"),
            "sessions",
            ["session_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("evaluation_runs") as batch_op:
        batch_op.drop_constraint(
            op.f("fk_evaluation_runs_session_id_sessions"), type_="foreignkey"
        )
        batch_op.drop_index(op.f("ix_evaluation_runs_session_id"))
        batch_op.drop_column("memory_retrieved")
        batch_op.drop_column("outcome")
        batch_op.drop_column("session_id")
