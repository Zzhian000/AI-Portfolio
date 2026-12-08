"""Add versioned terms consent fields.

Revision ID: 0002_terms_consent
Revises: 0001_baseline
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0002_terms_consent"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def _user_columns() -> set[str]:
    return {
        column["name"]
        for column in sa.inspect(op.get_bind()).get_columns("users")
    }


def upgrade() -> None:
    columns = _user_columns()
    if "terms_version" not in columns:
        op.add_column(
            "users",
            sa.Column("terms_version", sa.String(length=32), nullable=True),
        )
    if "terms_accepted_at" not in columns:
        op.add_column(
            "users",
            sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        columns = _user_columns()
        if "terms_accepted_at" in columns:
            batch.drop_column("terms_accepted_at")
        if "terms_version" in columns:
            batch.drop_column("terms_version")
