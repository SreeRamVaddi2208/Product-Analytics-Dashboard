import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Request
from sqlalchemy import text

from app.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pipeline", tags=["Pipeline"])


@router.post("/webhook")
async def receive_webhook(request: Request):
    """Receive real-time OTT event data (watch sessions, app events, payments)."""
    payload = await request.json()
    event_kind = payload.get("kind", "app_event")

    async with AsyncSessionLocal() as session:
        try:
            if event_kind == "watch_session":
                await session.execute(
                    text("""
                        INSERT INTO analytics.fact_watch_sessions
                            (subscriber_id, content_id, watch_duration_sec, device, started_at, completed)
                        VALUES (:subscriber_id, :content_id, :duration, :device, :started_at, :completed)
                    """),
                    {
                        "subscriber_id": str(payload["subscriber_id"]),
                        "content_id": str(payload["content_id"]),
                        "duration": int(payload.get("watch_duration_sec", 0)),
                        "device": payload.get("device"),
                        "started_at": payload.get("started_at", datetime.now(timezone.utc).isoformat()),
                        "completed": bool(payload.get("completed", False)),
                    },
                )
            elif event_kind == "payment":
                await session.execute(
                    text("""
                        INSERT INTO analytics.fact_payments
                            (subscriber_id, amount_inr, plan, status, payment_method, paid_at)
                        VALUES (:subscriber_id, :amount_inr, :plan, :status, :method, :paid_at)
                    """),
                    {
                        "subscriber_id": str(payload["subscriber_id"]),
                        "amount_inr": float(payload.get("amount_inr", 0)),
                        "plan": payload.get("plan", "free"),
                        "status": payload.get("status", "success"),
                        "method": payload.get("payment_method"),
                        "paid_at": payload.get("paid_at", datetime.now(timezone.utc).isoformat()),
                    },
                )
            else:
                await session.execute(
                    text("""
                        INSERT INTO analytics.fact_app_events
                            (subscriber_id, event_type, properties, occurred_at)
                        VALUES (:subscriber_id, :event_type, CAST(:properties AS jsonb), :occurred_at)
                    """),
                    {
                        "subscriber_id": str(payload.get("subscriber_id", "")),
                        "event_type": payload.get("event_type", "unknown"),
                        "properties": str(payload.get("properties", "{}")),
                        "occurred_at": datetime.now(timezone.utc),
                    },
                )

            await session.commit()
            logger.info(f"Webhook processed: {event_kind}")
            return {"status": "accepted", "kind": event_kind}

        except Exception as e:
            await session.rollback()
            logger.error(f"Webhook processing failed: {e}")
            return {"status": "error", "detail": str(e)}
