import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database import get_db
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/export", tags=["Export"], dependencies=[Depends(get_current_user)])


@router.get("/content-report")
async def export_content_report(db: AsyncSession = Depends(get_db)):
    """Export top content performance as CSV."""
    result = await db.execute(text("""
        SELECT c.title, c.genre, c.language, c.content_type,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours,
               ROUND(AVG(CASE WHEN w.completed THEN 100.0 ELSE 0.0 END), 1) AS completion_rate_pct,
               COUNT(DISTINCT w.subscriber_id) AS unique_viewers
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '30 days'
        GROUP BY c.title, c.genre, c.language, c.content_type
        ORDER BY watch_hours DESC
    """))
    rows = result.mappings().all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Title", "Genre", "Language", "Type", "Watch Hours", "Completion %", "Unique Viewers"])
    for r in rows:
        writer.writerow([r["title"], r["genre"], r["language"], r["content_type"],
                         r["watch_hours"], r["completion_rate_pct"], r["unique_viewers"]])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=content_report.csv"},
    )


@router.get("/revenue-report")
async def export_revenue_report(db: AsyncSession = Depends(get_db)):
    """Export monthly revenue and plan breakdown as CSV."""
    trend_result = await db.execute(text("""
        WITH months AS (
            SELECT generate_series(
                DATE_TRUNC('month', NOW() - INTERVAL '11 months'),
                DATE_TRUNC('month', NOW()),
                '1 month'::INTERVAL
            )::DATE AS month
        )
        SELECT m.month,
               COALESCE(ROUND(SUM(p.amount_inr)::NUMERIC, 2), 0) AS revenue_inr,
               COUNT(DISTINCT p.subscriber_id) AS paying_subscribers
        FROM months m
        LEFT JOIN analytics.fact_payments p
            ON DATE_TRUNC('month', p.paid_at) = m.month AND p.status = 'success'
        GROUP BY m.month ORDER BY m.month
    """))
    plan_result = await db.execute(text("""
        SELECT p.plan, COUNT(DISTINCT p.subscriber_id) AS subscribers,
               ROUND(SUM(p.amount_inr)::NUMERIC, 2) AS total_revenue
        FROM analytics.fact_payments p
        WHERE p.status = 'success' AND p.paid_at >= DATE_TRUNC('month', NOW())
        GROUP BY p.plan ORDER BY total_revenue DESC
    """))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Monthly Revenue Trend"])
    writer.writerow(["Month", "Revenue (INR)", "Paying Subscribers"])
    for r in trend_result.mappings().all():
        writer.writerow([str(r["month"]), r["revenue_inr"], r["paying_subscribers"]])
    writer.writerow([])
    writer.writerow(["Plan Breakdown (Current Month)"])
    writer.writerow(["Plan", "Subscribers", "Total Revenue (INR)"])
    for r in plan_result.mappings().all():
        writer.writerow([r["plan"], r["subscribers"], r["total_revenue"]])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=revenue_report.csv"},
    )
