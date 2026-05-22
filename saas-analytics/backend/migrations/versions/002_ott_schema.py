"""OTT streaming analytics schema

Revision ID: 002
Revises: 001
Create Date: 2026-05-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "dim_content",
        sa.Column("content_id", sa.String(50), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("genre", sa.String(100), nullable=False),
        sa.Column("language", sa.String(50), nullable=False),
        sa.Column("content_type", sa.String(30), nullable=False),
        sa.Column("duration_min", sa.Integer, nullable=False),
        sa.Column("release_date", sa.Date, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_table(
        "dim_subscribers",
        sa.Column("subscriber_id", sa.String(50), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("plan_name", sa.String(50), nullable=False, server_default="free"),
        sa.Column("signup_date", sa.Date, nullable=False),
        sa.Column("state", sa.String(100)),
        sa.Column("city", sa.String(100)),
        sa.Column("device_type", sa.String(30)),
        sa.Column("language_pref", sa.String(50)),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("TRUE")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_table(
        "fact_watch_sessions",
        sa.Column("session_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("subscriber_id", sa.String(50), sa.ForeignKey("analytics.dim_subscribers.subscriber_id")),
        sa.Column("content_id", sa.String(50), sa.ForeignKey("analytics.dim_content.content_id")),
        sa.Column("watch_duration_sec", sa.Integer, nullable=False),
        sa.Column("device", sa.String(30)),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed", sa.Boolean, server_default=sa.text("FALSE")),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_table(
        "fact_app_events",
        sa.Column("event_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("subscriber_id", sa.String(50), sa.ForeignKey("analytics.dim_subscribers.subscriber_id")),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("properties", JSONB, server_default=sa.text("'{}'")),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_index("idx_watch_subscriber", "fact_watch_sessions", ["subscriber_id"], schema="analytics")
    op.create_index("idx_watch_content", "fact_watch_sessions", ["content_id"], schema="analytics")
    op.create_index("idx_watch_started", "fact_watch_sessions", [sa.text("started_at DESC")], schema="analytics")
    op.create_index("idx_app_events_subscriber", "fact_app_events", ["subscriber_id"], schema="analytics")
    op.create_index("idx_app_events_type", "fact_app_events", ["event_type"], schema="analytics")
    op.create_index("idx_app_events_occurred", "fact_app_events", [sa.text("occurred_at DESC")], schema="analytics")
    op.create_index("idx_dim_subscribers_state", "dim_subscribers", ["state"], schema="analytics")
    op.create_index("idx_dim_subscribers_plan", "dim_subscribers", ["plan_name"], schema="analytics")
    op.create_index("idx_dim_content_genre", "dim_content", ["genre"], schema="analytics")
    op.create_index("idx_dim_content_language", "dim_content", ["language"], schema="analytics")


def downgrade() -> None:
    op.drop_table("fact_app_events", schema="analytics")
    op.drop_table("fact_watch_sessions", schema="analytics")
    op.drop_table("dim_subscribers", schema="analytics")
    op.drop_table("dim_content", schema="analytics")
