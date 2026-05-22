"""Billing / payments schema

Revision ID: 003
Revises: 002
Create Date: 2026-05-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "fact_payments",
        sa.Column("payment_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("subscriber_id", sa.String(50), sa.ForeignKey("analytics.dim_subscribers.subscriber_id")),
        sa.Column("amount_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("plan", sa.String(50), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="success"),
        sa.Column("payment_method", sa.String(50)),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_index("idx_payments_subscriber", "fact_payments", ["subscriber_id"], schema="analytics")
    op.create_index("idx_payments_status", "fact_payments", ["status"], schema="analytics")
    op.create_index("idx_payments_paid_at", "fact_payments", [sa.text("paid_at DESC")], schema="analytics")


def downgrade() -> None:
    op.drop_table("fact_payments", schema="analytics")
