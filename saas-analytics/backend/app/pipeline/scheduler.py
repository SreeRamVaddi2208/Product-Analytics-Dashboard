import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import text

from app.config import settings
from app.database import AsyncSessionLocal
from app.pipeline.extractor import extract_from_postgres
from app.pipeline.loader import (
    insert_app_events,
    insert_payments,
    insert_watch_sessions,
    log_pipeline_run,
    upsert_content,
    upsert_subscribers,
)
from app.pipeline.transformer import (
    transform_app_events,
    transform_content,
    transform_ott_subscribers,
    transform_payments,
    transform_watch_sessions,
)

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

OTT_CONTENT_QUERY = """
    SELECT id, title, genre, language, content_type, duration_min, release_date
    FROM content_catalog
    WHERE updated_at > :watermark
"""

OTT_SUBSCRIBERS_QUERY = """
    SELECT id, email, plan, signup_date, state, city, device_type, language_pref, is_active
    FROM subscribers
    WHERE updated_at > :watermark
"""

OTT_WATCH_QUERY = """
    SELECT subscriber_id, content_id, watch_duration_sec, device, started_at, completed
    FROM watch_sessions
    WHERE updated_at > :watermark
"""

OTT_EVENTS_QUERY = """
    SELECT subscriber_id, event_type, properties, created_at
    FROM app_events
    WHERE created_at > :watermark
"""

OTT_PAYMENTS_QUERY = """
    SELECT subscriber_id, amount_inr, plan, status, payment_method, paid_at
    FROM payments
    WHERE updated_at > :watermark
"""


async def get_watermark(session, source_table: str) -> datetime:
    result = await session.execute(
        text("SELECT last_loaded_at FROM analytics.etl_watermarks WHERE source_table = :t"),
        {"t": source_table},
    )
    row = result.scalar_one_or_none()
    return row if row else EPOCH


async def set_watermark(session, source_table: str, ts: datetime) -> None:
    await session.execute(
        text("""
            INSERT INTO analytics.etl_watermarks (source_table, last_loaded_at, updated_at)
            VALUES (:t, :ts, NOW())
            ON CONFLICT (source_table)
            DO UPDATE SET last_loaded_at = :ts, updated_at = NOW()
        """),
        {"t": source_table, "ts": ts},
    )
    await session.commit()


async def run_ott_pipeline():
    source = "ott_source"
    run_start = datetime.now(timezone.utc)
    try:
        async with AsyncSessionLocal() as wm_session:
            wm_content = await get_watermark(wm_session, "content_catalog")
            wm_subs = await get_watermark(wm_session, "subscribers")
            wm_watch = await get_watermark(wm_session, "watch_sessions")
            wm_events = await get_watermark(wm_session, "app_events")
            wm_payments = await get_watermark(wm_session, "payments")

        raw_content = extract_from_postgres(OTT_CONTENT_QUERY, {"watermark": wm_content})
        clean_content = transform_content(raw_content)

        raw_subs = extract_from_postgres(OTT_SUBSCRIBERS_QUERY, {"watermark": wm_subs})
        clean_subs = transform_ott_subscribers(raw_subs)

        raw_watch = extract_from_postgres(OTT_WATCH_QUERY, {"watermark": wm_watch})
        clean_watch = transform_watch_sessions(raw_watch)

        raw_events = extract_from_postgres(OTT_EVENTS_QUERY, {"watermark": wm_events})
        clean_events = transform_app_events(raw_events)

        raw_payments = extract_from_postgres(OTT_PAYMENTS_QUERY, {"watermark": wm_payments})
        clean_payments = transform_payments(raw_payments)

        async with AsyncSessionLocal() as session:
            loaded_content = await upsert_content(clean_content, session)
            loaded_subs = await upsert_subscribers(clean_subs, session)
            loaded_watch = await insert_watch_sessions(clean_watch, session)
            loaded_events = await insert_app_events(clean_events, session)
            loaded_payments = await insert_payments(clean_payments, session)

            total_extracted = len(raw_content) + len(raw_subs) + len(raw_watch) + len(raw_events) + len(raw_payments)
            total_loaded = loaded_content + loaded_subs + loaded_watch + loaded_events + loaded_payments
            await log_pipeline_run(session, source, "success", total_extracted, total_loaded)

        async with AsyncSessionLocal() as wm_session:
            await set_watermark(wm_session, "content_catalog", run_start)
            await set_watermark(wm_session, "subscribers", run_start)
            await set_watermark(wm_session, "watch_sessions", run_start)
            await set_watermark(wm_session, "app_events", run_start)
            await set_watermark(wm_session, "payments", run_start)

        logger.info(f"OTT pipeline complete: {total_extracted} extracted, {total_loaded} loaded (incremental).")
    except Exception as e:
        logger.error(f"OTT pipeline error: {e}")
        async with AsyncSessionLocal() as err_session:
            await log_pipeline_run(err_session, source, "failed", 0, 0, str(e)[:500])


def start_scheduler():
    interval = settings.poll_interval_seconds

    scheduler.add_job(
        run_ott_pipeline,
        IntervalTrigger(seconds=interval),
        id="ott_pipeline",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"Pipeline scheduler started (incremental ETL). Polling every {interval}s.")
