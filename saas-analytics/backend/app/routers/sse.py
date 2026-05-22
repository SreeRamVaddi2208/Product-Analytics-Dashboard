import asyncio
import json
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import text

from app.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/stream", tags=["SSE"])


async def live_ops_generator():
    """Yield live ops metrics as SSE events every 5 seconds."""
    while True:
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(text("""
                    SELECT
                        (SELECT COUNT(DISTINCT subscriber_id)
                         FROM analytics.fact_watch_sessions
                         WHERE started_at >= NOW() - INTERVAL '15 minutes') AS concurrent_viewers,
                        (SELECT COUNT(DISTINCT subscriber_id)
                         FROM analytics.fact_watch_sessions
                         WHERE started_at >= NOW() - INTERVAL '1 hour') AS viewers_last_hour,
                        (SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1)
                         FROM analytics.fact_watch_sessions
                         WHERE started_at >= NOW() - INTERVAL '1 day') AS watch_hours_today
                """))
                row = result.mappings().first()
                data = dict(row) if row else {}
                for k, v in data.items():
                    if v is not None and not isinstance(v, (int, float, str, bool)):
                        data[k] = float(v)
                yield f"data: {json.dumps(data)}\n\n"
        except Exception as e:
            logger.error(f"SSE error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        await asyncio.sleep(5)


@router.get("/live-ops")
async def stream_live_ops():
    """Server-Sent Events stream for live operations metrics."""
    return StreamingResponse(
        live_ops_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
