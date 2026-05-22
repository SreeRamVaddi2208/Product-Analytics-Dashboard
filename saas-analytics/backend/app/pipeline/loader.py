import logging

import pandas as pd
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


def _clean(val):
    """Convert Pandas NaT/NaN to None so asyncpg doesn't choke."""
    if val is None:
        return None
    if pd.isna(val):
        return None
    return val


async def upsert_users(df: pd.DataFrame, session: AsyncSession) -> int:
    """Upsert user records into dim_users. Returns rows loaded."""
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.dim_users
                    (external_id, email, plan_name, signup_date, country, company_name, is_active, updated_at)
                VALUES
                    (:external_id, :email, :plan_name, :signup_date, :country, :company_name, :is_active, NOW())
                ON CONFLICT (external_id)
                DO UPDATE SET
                    email = EXCLUDED.email,
                    plan_name = EXCLUDED.plan_name,
                    is_active = EXCLUDED.is_active,
                    updated_at = NOW()
            """),
            {
                "external_id": str(row["external_id"]),
                "email": row["email"],
                "plan_name": row.get("plan_name", "free"),
                "signup_date": row["signup_date"],
                "country": row.get("country"),
                "company_name": row.get("company_name"),
                "is_active": bool(row.get("is_active", True)),
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Upserted {loaded} user records.")
    return loaded


async def insert_subscriptions(df: pd.DataFrame, session: AsyncSession) -> int:
    """Insert subscription records into fact_subscriptions."""
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.fact_subscriptions
                    (user_id, mrr, status, billing_cycle, start_date, end_date, cancelled_at, cancellation_reason)
                SELECT u.user_id, :mrr, :status, :billing_cycle, :start_date, :end_date, :cancelled_at, :cancellation_reason
                FROM analytics.dim_users u
                WHERE u.external_id = :external_id
            """),
            {
                "external_id": str(row.get("external_id", row.get("user_id", ""))),
                "mrr": float(row["mrr"]),
                "status": row["status"],
                "billing_cycle": row.get("billing_cycle", "monthly"),
                "start_date": _clean(row["start_date"]),
                "end_date": _clean(row.get("end_date")),
                "cancelled_at": _clean(row.get("cancelled_at")),
                "cancellation_reason": _clean(row.get("cancellation_reason")),
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Inserted {loaded} subscription records.")
    return loaded


async def insert_events(df: pd.DataFrame, session: AsyncSession) -> int:
    """Bulk insert event records."""
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        props = _clean(row.get("properties"))
        if props is None:
            props = "{}"
        await session.execute(
            text("""
                INSERT INTO analytics.fact_events
                    (user_id, event_type, feature_name, session_id, properties, occurred_at)
                SELECT u.user_id, :event_type, :feature_name, :session_id, CAST(:properties AS jsonb), :occurred_at
                FROM analytics.dim_users u
                WHERE u.external_id = :external_id
            """),
            {
                "external_id": str(row["user_id"]),
                "event_type": row["event_type"],
                "feature_name": _clean(row.get("feature_name")),
                "session_id": _clean(row.get("session_id")),
                "properties": str(props),
                "occurred_at": row["occurred_at"],
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Inserted {loaded} event records.")
    return loaded


async def insert_revenue_events(df: pd.DataFrame, session: AsyncSession) -> int:
    """Insert MRR movement events into fact_revenue_events."""
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.fact_revenue_events
                    (user_id, event_type, mrr_delta, occurred_date)
                SELECT u.user_id, :event_type, :mrr_delta, :occurred_date
                FROM analytics.dim_users u
                WHERE u.external_id = :external_id
            """),
            {
                "external_id": str(row["user_id"]),
                "event_type": row["event_type"],
                "mrr_delta": float(row["mrr_delta"]),
                "occurred_date": row["occurred_date"],
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Inserted {loaded} revenue event records.")
    return loaded


# ── OTT Loaders ──


async def upsert_content(df: pd.DataFrame, session: AsyncSession) -> int:
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.dim_content
                    (content_id, title, genre, language, content_type, duration_min, release_date, updated_at)
                VALUES
                    (:content_id, :title, :genre, :language, :content_type, :duration_min, :release_date, NOW())
                ON CONFLICT (content_id)
                DO UPDATE SET
                    title = EXCLUDED.title,
                    genre = EXCLUDED.genre,
                    language = EXCLUDED.language,
                    content_type = EXCLUDED.content_type,
                    duration_min = EXCLUDED.duration_min,
                    updated_at = NOW()
            """),
            {
                "content_id": str(row["content_id"]),
                "title": row["title"],
                "genre": row["genre"],
                "language": row["language"],
                "content_type": row["content_type"],
                "duration_min": int(row["duration_min"]),
                "release_date": row["release_date"],
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Upserted {loaded} content records.")
    return loaded


async def upsert_subscribers(df: pd.DataFrame, session: AsyncSession) -> int:
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.dim_subscribers
                    (subscriber_id, email, plan_name, signup_date, state, city, device_type, language_pref, is_active, updated_at)
                VALUES
                    (:subscriber_id, :email, :plan_name, :signup_date, :state, :city, :device_type, :language_pref, :is_active, NOW())
                ON CONFLICT (subscriber_id)
                DO UPDATE SET
                    email = EXCLUDED.email,
                    plan_name = EXCLUDED.plan_name,
                    state = EXCLUDED.state,
                    city = EXCLUDED.city,
                    device_type = EXCLUDED.device_type,
                    language_pref = EXCLUDED.language_pref,
                    is_active = EXCLUDED.is_active,
                    updated_at = NOW()
            """),
            {
                "subscriber_id": str(row["subscriber_id"]),
                "email": row["email"],
                "plan_name": row.get("plan_name", "free"),
                "signup_date": row["signup_date"],
                "state": _clean(row.get("state")),
                "city": _clean(row.get("city")),
                "device_type": _clean(row.get("device_type")),
                "language_pref": _clean(row.get("language_pref")),
                "is_active": bool(row.get("is_active", True)),
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Upserted {loaded} subscriber records.")
    return loaded


async def insert_watch_sessions(df: pd.DataFrame, session: AsyncSession) -> int:
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.fact_watch_sessions
                    (subscriber_id, content_id, watch_duration_sec, device, started_at, completed)
                VALUES
                    (:subscriber_id, :content_id, :watch_duration_sec, :device, :started_at, :completed)
            """),
            {
                "subscriber_id": str(row["subscriber_id"]),
                "content_id": str(row["content_id"]),
                "watch_duration_sec": int(row["watch_duration_sec"]),
                "device": _clean(row.get("device")),
                "started_at": row["started_at"],
                "completed": bool(row.get("completed", False)),
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Inserted {loaded} watch session records.")
    return loaded


async def insert_app_events(df: pd.DataFrame, session: AsyncSession) -> int:
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        props = _clean(row.get("properties"))
        if props is None:
            props = "{}"
        await session.execute(
            text("""
                INSERT INTO analytics.fact_app_events
                    (subscriber_id, event_type, properties, occurred_at)
                VALUES
                    (:subscriber_id, :event_type, CAST(:properties AS jsonb), :occurred_at)
            """),
            {
                "subscriber_id": str(row["subscriber_id"]),
                "event_type": row["event_type"],
                "properties": str(props),
                "occurred_at": row["occurred_at"],
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Inserted {loaded} app event records.")
    return loaded


async def insert_payments(df: pd.DataFrame, session: AsyncSession) -> int:
    if df.empty:
        return 0
    loaded = 0
    for _, row in df.iterrows():
        await session.execute(
            text("""
                INSERT INTO analytics.fact_payments
                    (subscriber_id, amount_inr, plan, status, payment_method, paid_at)
                VALUES
                    (:subscriber_id, :amount_inr, :plan, :status, :payment_method, :paid_at)
            """),
            {
                "subscriber_id": str(row["subscriber_id"]),
                "amount_inr": float(row["amount_inr"]),
                "plan": row["plan"],
                "status": row["status"],
                "payment_method": _clean(row.get("payment_method")),
                "paid_at": row["paid_at"],
            },
        )
        loaded += 1
    await session.commit()
    logger.info(f"Inserted {loaded} payment records.")
    return loaded


async def log_pipeline_run(
    session: AsyncSession,
    source_name: str,
    status: str,
    rows_extracted: int = 0,
    rows_loaded: int = 0,
    error_message: str = None,
) -> None:
    """Record ETL pipeline run audit entry."""
    await session.execute(
        text("""
            INSERT INTO analytics.pipeline_runs
                (source_name, status, rows_extracted, rows_loaded, error_message, completed_at)
            VALUES
                (:source_name, :status, :rows_extracted, :rows_loaded, :error_message, NOW())
        """),
        {
            "source_name": source_name,
            "status": status,
            "rows_extracted": rows_extracted,
            "rows_loaded": rows_loaded,
            "error_message": error_message,
        },
    )
    await session.commit()
