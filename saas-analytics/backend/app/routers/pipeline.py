from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database import get_db
from app.routers.auth import require_admin
from app.pipeline.webhook_handler import router as webhook_router

router = APIRouter(prefix="/api/pipeline", tags=["Pipeline"], dependencies=[Depends(require_admin)])


@router.get("/status")
async def get_pipeline_status(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Return recent pipeline runs grouped by source."""
    result = await db.execute(
        text("""
            SELECT run_id, source_name, status, rows_extracted, rows_loaded,
                   error_message, started_at, completed_at
            FROM analytics.pipeline_runs
            ORDER BY started_at DESC
            LIMIT :limit
        """),
        {"limit": limit},
    )
    rows = result.mappings().all()
    return {"data": [dict(r) for r in rows]}


@router.get("/health")
async def pipeline_health(db: AsyncSession = Depends(get_db)):
    """Quick health check: last run per source and whether it succeeded."""
    result = await db.execute(text("""
        SELECT DISTINCT ON (source_name)
            source_name, status, started_at, completed_at, error_message
        FROM analytics.pipeline_runs
        ORDER BY source_name, started_at DESC
    """))
    rows = result.mappings().all()
    sources = {r["source_name"]: dict(r) for r in rows}
    all_healthy = all(s["status"] == "success" for s in sources.values())
    return {"healthy": all_healthy, "sources": sources}
