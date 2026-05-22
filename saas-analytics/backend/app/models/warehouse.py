import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from app.database import Base

SCHEMA = "analytics"


class DimUser(Base):
    __tablename__ = "dim_users"
    __table_args__ = {"schema": SCHEMA}

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id = Column(String(255), unique=True, nullable=False)
    email = Column(String(320), nullable=False)
    plan_name = Column(String(100))
    signup_date = Column(Date, nullable=False)
    country = Column(String(100))
    company_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class DimPlan(Base):
    __tablename__ = "dim_plans"
    __table_args__ = {"schema": SCHEMA}

    plan_id = Column(Integer, primary_key=True, autoincrement=True)
    plan_name = Column(String(100), unique=True, nullable=False)
    monthly_price = Column(Numeric(10, 2), nullable=False)
    annual_price = Column(Numeric(10, 2))
    feature_limit = Column(Integer)
    is_active = Column(Boolean, default=True)


class DimDate(Base):
    __tablename__ = "dim_dates"
    __table_args__ = {"schema": SCHEMA}

    date_id = Column(Date, primary_key=True)
    year = Column(Integer)
    quarter = Column(Integer)
    month = Column(Integer)
    week = Column(Integer)
    day_of_week = Column(Integer)
    is_weekend = Column(Boolean)


class FactSubscription(Base):
    __tablename__ = "fact_subscriptions"
    __table_args__ = (
        Index("idx_fact_subscriptions_user", "user_id"),
        Index("idx_fact_subscriptions_status", "status"),
        Index("idx_fact_subscriptions_recorded", "recorded_at", postgresql_ops={"recorded_at": "DESC"}),
        {"schema": SCHEMA},
    )

    subscription_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey(f"{SCHEMA}.dim_users.user_id"))
    plan_id = Column(Integer, ForeignKey(f"{SCHEMA}.dim_plans.plan_id"))
    mrr = Column(Numeric(12, 2), nullable=False)
    arr = Column(Numeric(12, 2), Computed("mrr * 12"))
    status = Column(String(50), nullable=False)
    trial_end_date = Column(Date)
    billing_cycle = Column(String(20))
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)
    cancelled_at = Column(DateTime(timezone=True))
    cancellation_reason = Column(String(500))
    recorded_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class FactEvent(Base):
    __tablename__ = "fact_events"
    __table_args__ = (
        Index("idx_fact_events_user", "user_id"),
        Index("idx_fact_events_type", "event_type"),
        Index("idx_fact_events_occurred", "occurred_at", postgresql_ops={"occurred_at": "DESC"}),
        {"schema": SCHEMA},
    )

    event_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey(f"{SCHEMA}.dim_users.user_id"))
    event_type = Column(String(100), nullable=False)
    feature_name = Column(String(100))
    session_id = Column(String(255))
    properties = Column(JSONB)
    occurred_at = Column(DateTime(timezone=True), nullable=False)
    ingested_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class FactRevenueEvent(Base):
    __tablename__ = "fact_revenue_events"
    __table_args__ = (
        Index("idx_fact_revenue_date", "occurred_date", postgresql_ops={"occurred_date": "DESC"}),
        {"schema": SCHEMA},
    )

    revenue_event_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey(f"{SCHEMA}.dim_users.user_id"))
    event_type = Column(String(50), nullable=False)
    mrr_delta = Column(Numeric(12, 2), nullable=False)
    plan_id = Column(Integer, ForeignKey(f"{SCHEMA}.dim_plans.plan_id"))
    occurred_date = Column(Date, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    __table_args__ = (
        Index("idx_pipeline_runs_source", "source_name", "started_at", postgresql_ops={"started_at": "DESC"}),
        {"schema": SCHEMA},
    )

    run_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_name = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False)
    rows_extracted = Column(Integer, default=0)
    rows_loaded = Column(Integer, default=0)
    error_message = Column(Text)
    started_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    completed_at = Column(DateTime(timezone=True))


# ── OTT Analytics Tables ──


class DimContent(Base):
    __tablename__ = "dim_content"
    __table_args__ = (
        Index("idx_dim_content_genre", "genre"),
        Index("idx_dim_content_language", "language"),
        {"schema": SCHEMA},
    )

    content_id = Column(String(50), primary_key=True)
    title = Column(String(500), nullable=False)
    genre = Column(String(100), nullable=False)
    language = Column(String(50), nullable=False)
    content_type = Column(String(30), nullable=False)
    duration_min = Column(Integer, nullable=False)
    release_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class DimSubscriber(Base):
    __tablename__ = "dim_subscribers"
    __table_args__ = (
        Index("idx_dim_subscribers_state", "state"),
        Index("idx_dim_subscribers_plan", "plan_name"),
        {"schema": SCHEMA},
    )

    subscriber_id = Column(String(50), primary_key=True)
    email = Column(String(320), nullable=False)
    plan_name = Column(String(50), nullable=False, default="free")
    signup_date = Column(Date, nullable=False)
    state = Column(String(100))
    city = Column(String(100))
    device_type = Column(String(30))
    language_pref = Column(String(50))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class FactWatchSession(Base):
    __tablename__ = "fact_watch_sessions"
    __table_args__ = (
        Index("idx_watch_subscriber", "subscriber_id"),
        Index("idx_watch_content", "content_id"),
        {"schema": SCHEMA},
    )

    session_id = Column(Integer, primary_key=True, autoincrement=True)
    subscriber_id = Column(String(50), ForeignKey(f"{SCHEMA}.dim_subscribers.subscriber_id"))
    content_id = Column(String(50), ForeignKey(f"{SCHEMA}.dim_content.content_id"))
    watch_duration_sec = Column(Integer, nullable=False)
    device = Column(String(30))
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed = Column(Boolean, default=False)
    ingested_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class FactAppEvent(Base):
    __tablename__ = "fact_app_events"
    __table_args__ = (
        Index("idx_app_events_subscriber", "subscriber_id"),
        Index("idx_app_events_type", "event_type"),
        {"schema": SCHEMA},
    )

    event_id = Column(Integer, primary_key=True, autoincrement=True)
    subscriber_id = Column(String(50), ForeignKey(f"{SCHEMA}.dim_subscribers.subscriber_id"))
    event_type = Column(String(100), nullable=False)
    properties = Column(JSONB, default={})
    occurred_at = Column(DateTime(timezone=True), nullable=False)
    ingested_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class FactPayment(Base):
    __tablename__ = "fact_payments"
    __table_args__ = (
        Index("idx_payments_subscriber", "subscriber_id"),
        Index("idx_payments_status", "status"),
        {"schema": SCHEMA},
    )

    payment_id = Column(Integer, primary_key=True, autoincrement=True)
    subscriber_id = Column(String(50), ForeignKey(f"{SCHEMA}.dim_subscribers.subscriber_id"))
    amount_inr = Column(Numeric(10, 2), nullable=False)
    plan = Column(String(50), nullable=False)
    status = Column(String(30), nullable=False, default="success")
    payment_method = Column(String(50))
    paid_at = Column(DateTime(timezone=True), nullable=False)
    ingested_at = Column(DateTime(timezone=True), default=datetime.utcnow)
