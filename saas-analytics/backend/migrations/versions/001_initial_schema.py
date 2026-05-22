"""Initial analytics schema

Revision ID: 001
Revises:
Create Date: 2026-05-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS analytics")

    # ── DIMENSION TABLES ──

    op.create_table(
        "dim_users",
        sa.Column("user_id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("external_id", sa.String(255), unique=True, nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("plan_name", sa.String(100)),
        sa.Column("signup_date", sa.Date, nullable=False),
        sa.Column("country", sa.String(100)),
        sa.Column("company_name", sa.String(255)),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("TRUE")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_table(
        "dim_plans",
        sa.Column("plan_id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("plan_name", sa.String(100), unique=True, nullable=False),
        sa.Column("monthly_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("annual_price", sa.Numeric(10, 2)),
        sa.Column("feature_limit", sa.Integer),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("TRUE")),
        schema="analytics",
    )

    op.create_table(
        "dim_dates",
        sa.Column("date_id", sa.Date, primary_key=True),
        sa.Column("year", sa.Integer),
        sa.Column("quarter", sa.Integer),
        sa.Column("month", sa.Integer),
        sa.Column("week", sa.Integer),
        sa.Column("day_of_week", sa.Integer),
        sa.Column("is_weekend", sa.Boolean),
        schema="analytics",
    )

    # ── FACT TABLES ──

    op.create_table(
        "fact_subscriptions",
        sa.Column("subscription_id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("analytics.dim_users.user_id")),
        sa.Column("plan_id", sa.Integer, sa.ForeignKey("analytics.dim_plans.plan_id")),
        sa.Column("mrr", sa.Numeric(12, 2), nullable=False),
        sa.Column("arr", sa.Numeric(12, 2), sa.Computed("mrr * 12")),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("trial_end_date", sa.Date),
        sa.Column("billing_cycle", sa.String(20)),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("cancellation_reason", sa.String(500)),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_table(
        "fact_events",
        sa.Column("event_id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("analytics.dim_users.user_id")),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("feature_name", sa.String(100)),
        sa.Column("session_id", sa.String(255)),
        sa.Column("properties", JSONB),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    op.create_table(
        "fact_revenue_events",
        sa.Column("revenue_event_id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("analytics.dim_users.user_id")),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("mrr_delta", sa.Numeric(12, 2), nullable=False),
        sa.Column("plan_id", sa.Integer, sa.ForeignKey("analytics.dim_plans.plan_id")),
        sa.Column("occurred_date", sa.Date, nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )

    # ── PIPELINE AUDIT TABLE ──

    op.create_table(
        "pipeline_runs",
        sa.Column("run_id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("source_name", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("rows_extracted", sa.Integer, server_default=sa.text("0")),
        sa.Column("rows_loaded", sa.Integer, server_default=sa.text("0")),
        sa.Column("error_message", sa.Text),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        schema="analytics",
    )

    # ── APP USERS (JWT auth) ──

    op.create_table(
        "app_users",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("username", sa.String(150), unique=True, nullable=False, index=True),
        sa.Column("email", sa.String(320), unique=True, nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("TRUE")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
    )

    # ── INDEXES ──

    op.create_index("idx_fact_subscriptions_user", "fact_subscriptions", ["user_id"], schema="analytics")
    op.create_index("idx_fact_subscriptions_status", "fact_subscriptions", ["status"], schema="analytics")
    op.create_index("idx_fact_subscriptions_recorded", "fact_subscriptions", [sa.text("recorded_at DESC")], schema="analytics")
    op.create_index("idx_fact_events_user", "fact_events", ["user_id"], schema="analytics")
    op.create_index("idx_fact_events_type", "fact_events", ["event_type"], schema="analytics")
    op.create_index("idx_fact_events_occurred", "fact_events", [sa.text("occurred_at DESC")], schema="analytics")
    op.create_index("idx_fact_revenue_date", "fact_revenue_events", [sa.text("occurred_date DESC")], schema="analytics")
    op.create_index("idx_pipeline_runs_source", "pipeline_runs", ["source_name", sa.text("started_at DESC")], schema="analytics")


def downgrade() -> None:
    op.drop_table("pipeline_runs", schema="analytics")
    op.drop_table("fact_revenue_events", schema="analytics")
    op.drop_table("fact_events", schema="analytics")
    op.drop_table("fact_subscriptions", schema="analytics")
    op.drop_table("dim_dates", schema="analytics")
    op.drop_table("dim_plans", schema="analytics")
    op.drop_table("dim_users", schema="analytics")
    op.drop_table("app_users")
    op.execute("DROP SCHEMA IF EXISTS analytics CASCADE")
