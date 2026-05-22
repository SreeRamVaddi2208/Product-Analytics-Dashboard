from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.database import get_db
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/kpi", tags=["KPI"], dependencies=[Depends(get_current_user)])


# ── OTT Endpoints ──


@router.get("/ott-summary")
async def get_ott_summary(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT
            (SELECT COUNT(*) FROM analytics.dim_subscribers WHERE is_active = TRUE) AS total_subscribers,
            (SELECT COUNT(DISTINCT subscriber_id)
             FROM analytics.fact_app_events
             WHERE event_type = 'app_open' AND occurred_at >= NOW() - INTERVAL '1 day') AS dau,
            (SELECT ROUND(AVG(watch_duration_sec) / 60.0, 1)
             FROM analytics.fact_watch_sessions
             WHERE started_at >= NOW() - INTERVAL '7 days') AS avg_watch_min,
            (SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1)
             FROM analytics.fact_watch_sessions
             WHERE started_at >= NOW() - INTERVAL '1 day') AS watch_hours_today,
            (SELECT COUNT(*) FROM analytics.dim_content) AS total_content
    """))
    row = result.mappings().first()
    return dict(row) if row else {}


@router.get("/watch-time")
async def get_watch_time(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT DATE_TRUNC('day', started_at)::DATE AS day,
               ROUND(SUM(watch_duration_sec) / 3600.0, 1) AS watch_hours
        FROM analytics.fact_watch_sessions
        WHERE started_at >= NOW() - INTERVAL '30 days'
        GROUP BY 1
        ORDER BY 1
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/content-performance")
async def get_content_performance(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT c.title, c.genre, c.language,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours,
               ROUND(AVG(CASE WHEN w.completed THEN 100.0 ELSE 0.0 END), 1) AS completion_rate
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '30 days'
        GROUP BY c.title, c.genre, c.language
        ORDER BY watch_hours DESC
        LIMIT 10
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/genre-breakdown")
async def get_genre_breakdown(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT c.genre,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '30 days'
        GROUP BY c.genre
        ORDER BY watch_hours DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/language-split")
async def get_language_split(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT c.language,
               COUNT(DISTINCT w.subscriber_id) AS viewers,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '30 days'
        GROUP BY c.language
        ORDER BY watch_hours DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/geo-distribution")
async def get_geo_distribution(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT s.state, COUNT(*) AS subscribers
        FROM analytics.dim_subscribers s
        WHERE s.is_active = TRUE AND s.state IS NOT NULL
        GROUP BY s.state
        ORDER BY subscribers DESC
        LIMIT 10
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/plan-distribution")
async def get_plan_distribution(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT plan_name, COUNT(*) AS subscribers
        FROM analytics.dim_subscribers
        WHERE is_active = TRUE
        GROUP BY plan_name
        ORDER BY subscribers DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/device-split")
async def get_device_split(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("""
        SELECT w.device,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
        FROM analytics.fact_watch_sessions w
        WHERE w.started_at >= NOW() - INTERVAL '30 days'
              AND w.device IS NOT NULL
        GROUP BY w.device
        ORDER BY watch_hours DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/ott-revenue")
async def get_ott_revenue(db: AsyncSession = Depends(get_db)):
    """Revenue from actual payments in fact_payments (INR)."""
    result = await db.execute(text("""
        SELECT
            COALESCE(ROUND(SUM(amount_inr) FILTER (
                WHERE status = 'success'
                AND paid_at >= DATE_TRUNC('month', NOW())
            )::NUMERIC, 2), 0) AS total_mrr,
            COALESCE(ROUND(SUM(amount_inr) FILTER (
                WHERE status = 'success'
                AND paid_at >= DATE_TRUNC('month', NOW())
            ) * 12.0, 2), 0) AS total_arr,
            COUNT(DISTINCT subscriber_id) FILTER (
                WHERE status = 'success'
                AND paid_at >= DATE_TRUNC('month', NOW())
            ) AS paid_subscribers,
            (SELECT COUNT(*) FROM analytics.dim_subscribers WHERE is_active = TRUE) AS total_active,
            COALESCE(ROUND(
                SUM(amount_inr) FILTER (WHERE status = 'success' AND paid_at >= DATE_TRUNC('month', NOW()))::NUMERIC /
                NULLIF(COUNT(DISTINCT subscriber_id) FILTER (WHERE status = 'success' AND paid_at >= DATE_TRUNC('month', NOW())), 0),
            2), 0) AS arpu,
            COUNT(*) FILTER (WHERE status = 'failed') AS failed_payments,
            COUNT(*) FILTER (WHERE status = 'refunded') AS refunds
        FROM analytics.fact_payments
    """))
    row = result.mappings().first()
    return dict(row) if row else {}


@router.get("/ott-revenue-trend")
async def get_ott_revenue_trend(db: AsyncSession = Depends(get_db)):
    """Monthly revenue trend from actual payments."""
    result = await db.execute(text("""
        WITH months AS (
            SELECT generate_series(
                DATE_TRUNC('month', NOW() - INTERVAL '11 months'),
                DATE_TRUNC('month', NOW()),
                '1 month'::INTERVAL
            )::DATE AS month
        )
        SELECT m.month,
               COALESCE(ROUND(SUM(p.amount_inr)::NUMERIC, 2), 0) AS total_mrr,
               COUNT(DISTINCT p.subscriber_id) AS paying_subscribers
        FROM months m
        LEFT JOIN analytics.fact_payments p
            ON DATE_TRUNC('month', p.paid_at) = m.month
           AND p.status = 'success'
        GROUP BY m.month
        ORDER BY m.month
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/ott-plan-revenue")
async def get_ott_plan_revenue(db: AsyncSession = Depends(get_db)):
    """Revenue breakdown by plan from actual payments this month."""
    result = await db.execute(text("""
        SELECT p.plan AS plan_name,
               COUNT(DISTINCT p.subscriber_id) AS subscribers,
               ROUND(AVG(p.amount_inr)::NUMERIC, 0) AS price_per_month,
               ROUND(SUM(p.amount_inr)::NUMERIC, 2) AS monthly_revenue
        FROM analytics.fact_payments p
        WHERE p.status = 'success'
          AND p.paid_at >= DATE_TRUNC('month', NOW())
        GROUP BY p.plan
        ORDER BY monthly_revenue DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/ott-churn")
async def get_ott_churn(db: AsyncSession = Depends(get_db)):
    """Churn metrics from dim_subscribers."""
    result = await db.execute(text("""
        SELECT
            COUNT(*) AS total_subscribers,
            COUNT(*) FILTER (WHERE is_active = TRUE) AS active,
            COUNT(*) FILTER (WHERE is_active = FALSE) AS churned,
            ROUND(
                COUNT(*) FILTER (WHERE is_active = FALSE)::NUMERIC /
                NULLIF(COUNT(*), 0) * 100,
            2) AS churn_rate_pct
        FROM analytics.dim_subscribers
    """))
    row = result.mappings().first()
    return dict(row) if row else {}


@router.get("/live-ops")
async def get_live_ops(db: AsyncSession = Depends(get_db)):
    """Live operations metrics: concurrent viewers, live vs VOD stats."""
    result = await db.execute(text("""
        SELECT
            (SELECT COUNT(DISTINCT subscriber_id)
             FROM analytics.fact_watch_sessions
             WHERE started_at >= NOW() - INTERVAL '15 minutes') AS concurrent_viewers,
            (SELECT COUNT(DISTINCT subscriber_id)
             FROM analytics.fact_watch_sessions
             WHERE started_at >= NOW() - INTERVAL '1 hour') AS viewers_last_hour,
            (SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1)
             FROM analytics.fact_watch_sessions w
             JOIN analytics.dim_content c ON c.content_id = w.content_id
             WHERE c.content_type = 'live'
               AND w.started_at >= NOW() - INTERVAL '7 days') AS live_watch_hours_7d,
            (SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1)
             FROM analytics.fact_watch_sessions w
             JOIN analytics.dim_content c ON c.content_id = w.content_id
             WHERE c.content_type != 'live'
               AND w.started_at >= NOW() - INTERVAL '7 days') AS vod_watch_hours_7d,
            (SELECT ROUND(AVG(CASE WHEN w.completed THEN 100.0 ELSE 0.0 END), 1)
             FROM analytics.fact_watch_sessions w
             JOIN analytics.dim_content c ON c.content_id = w.content_id
             WHERE c.content_type = 'live'
               AND w.started_at >= NOW() - INTERVAL '7 days') AS live_completion_pct,
            (SELECT ROUND(AVG(CASE WHEN w.completed THEN 100.0 ELSE 0.0 END), 1)
             FROM analytics.fact_watch_sessions w
             JOIN analytics.dim_content c ON c.content_id = w.content_id
             WHERE c.content_type != 'live'
               AND w.started_at >= NOW() - INTERVAL '7 days') AS vod_completion_pct
    """))
    row = result.mappings().first()
    return dict(row) if row else {}


@router.get("/live-ops/top-content")
async def get_live_top_content(db: AsyncSession = Depends(get_db)):
    """Top content currently being watched (last 2 hours)."""
    result = await db.execute(text("""
        SELECT c.title, c.content_type, c.genre,
               COUNT(DISTINCT w.subscriber_id) AS active_viewers,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '2 hours'
        GROUP BY c.title, c.content_type, c.genre
        ORDER BY active_viewers DESC
        LIMIT 10
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/retention")
async def get_retention(db: AsyncSession = Depends(get_db)):
    """Cohort retention: % of subscribers who watched within Day 7 and Day 30 of signup."""
    result = await db.execute(text("""
        WITH cohorts AS (
            SELECT
                DATE_TRUNC('month', s.signup_date::TIMESTAMP) AS cohort_month,
                s.subscriber_id,
                s.signup_date
            FROM analytics.dim_subscribers s
        ),
        watched AS (
            SELECT DISTINCT w.subscriber_id,
                   w.started_at::DATE AS watch_date
            FROM analytics.fact_watch_sessions w
        )
        SELECT
            c.cohort_month,
            COUNT(DISTINCT c.subscriber_id) AS cohort_size,
            COUNT(DISTINCT CASE
                WHEN wd.watch_date BETWEEN c.signup_date AND c.signup_date + 7
                THEN c.subscriber_id END) AS retained_d7,
            COUNT(DISTINCT CASE
                WHEN wd.watch_date BETWEEN c.signup_date AND c.signup_date + 30
                THEN c.subscriber_id END) AS retained_d30,
            ROUND(
                COUNT(DISTINCT CASE WHEN wd.watch_date BETWEEN c.signup_date AND c.signup_date + 7 THEN c.subscriber_id END)::NUMERIC /
                NULLIF(COUNT(DISTINCT c.subscriber_id), 0) * 100, 1
            ) AS retention_d7_pct,
            ROUND(
                COUNT(DISTINCT CASE WHEN wd.watch_date BETWEEN c.signup_date AND c.signup_date + 30 THEN c.subscriber_id END)::NUMERIC /
                NULLIF(COUNT(DISTINCT c.subscriber_id), 0) * 100, 1
            ) AS retention_d30_pct
        FROM cohorts c
        LEFT JOIN watched wd ON wd.subscriber_id = c.subscriber_id
        GROUP BY c.cohort_month
        ORDER BY c.cohort_month DESC
        LIMIT 12
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/insights")
async def get_insights(db: AsyncSession = Depends(get_db)):
    """Auto-generated natural-language insights about the OTT platform."""
    insights = []

    # Top genre
    r = await db.execute(text("""
        SELECT c.genre, ROUND(SUM(w.watch_duration_sec)/3600.0,1) AS hrs,
               ROUND(SUM(w.watch_duration_sec)*100.0 / NULLIF((SELECT SUM(watch_duration_sec) FROM analytics.fact_watch_sessions WHERE started_at >= NOW()-INTERVAL '7 days'),0),1) AS pct
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '7 days'
        GROUP BY c.genre ORDER BY hrs DESC LIMIT 1
    """))
    row = r.mappings().first()
    if row and row["genre"]:
        insights.append(f"{row['genre']} drove {row['pct']}% of watch hours this week ({row['hrs']}h total).")

    # Top state growth
    r = await db.execute(text("""
        SELECT state, COUNT(*) AS cnt
        FROM analytics.dim_subscribers
        WHERE is_active = TRUE AND state IS NOT NULL
        GROUP BY state ORDER BY cnt DESC LIMIT 1
    """))
    row = r.mappings().first()
    if row and row["state"]:
        insights.append(f"{row['state']} leads with {row['cnt']} active subscribers.")

    # Live vs VOD
    r = await db.execute(text("""
        SELECT
            ROUND(SUM(CASE WHEN c.content_type='live' THEN w.watch_duration_sec ELSE 0 END)/3600.0,1) AS live_hrs,
            ROUND(SUM(CASE WHEN c.content_type!='live' THEN w.watch_duration_sec ELSE 0 END)/3600.0,1) AS vod_hrs
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '7 days'
    """))
    row = r.mappings().first()
    if row and row["live_hrs"] and row["vod_hrs"]:
        total = float(row["live_hrs"]) + float(row["vod_hrs"])
        if total > 0:
            live_pct = round(float(row["live_hrs"]) / total * 100, 1)
            insights.append(f"Live content accounts for {live_pct}% of watch time ({row['live_hrs']}h vs {row['vod_hrs']}h VOD).")

    # Payment health
    r = await db.execute(text("""
        SELECT COUNT(*) FILTER (WHERE status='success') AS ok,
               COUNT(*) FILTER (WHERE status='failed') AS fail
        FROM analytics.fact_payments
        WHERE paid_at >= NOW() - INTERVAL '30 days'
    """))
    row = r.mappings().first()
    if row and row["ok"]:
        total_p = (row["ok"] or 0) + (row["fail"] or 0)
        if total_p > 0:
            success_rate = round(row["ok"] / total_p * 100, 1)
            insights.append(f"Payment success rate is {success_rate}% ({row['ok']} of {total_p} transactions this month).")

    return {"insights": insights}


@router.get("/content-performance-filtered")
async def get_content_performance_filtered(
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Content performance optionally filtered by subscriber state."""
    if state:
        result = await db.execute(text("""
            SELECT c.title, c.genre, c.language,
                   ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours,
                   ROUND(AVG(CASE WHEN w.completed THEN 100.0 ELSE 0.0 END), 1) AS completion_rate
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            JOIN analytics.dim_subscribers s ON s.subscriber_id = w.subscriber_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
              AND s.state = :state
            GROUP BY c.title, c.genre, c.language
            ORDER BY watch_hours DESC
            LIMIT 10
        """), {"state": state})
    else:
        result = await db.execute(text("""
            SELECT c.title, c.genre, c.language,
                   ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours,
                   ROUND(AVG(CASE WHEN w.completed THEN 100.0 ELSE 0.0 END), 1) AS completion_rate
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
            GROUP BY c.title, c.genre, c.language
            ORDER BY watch_hours DESC
            LIMIT 10
        """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/genre-breakdown-filtered")
async def get_genre_breakdown_filtered(
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Genre breakdown optionally filtered by subscriber state."""
    if state:
        result = await db.execute(text("""
            SELECT c.genre,
                   ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            JOIN analytics.dim_subscribers s ON s.subscriber_id = w.subscriber_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
              AND s.state = :state
            GROUP BY c.genre ORDER BY watch_hours DESC
        """), {"state": state})
    else:
        result = await db.execute(text("""
            SELECT c.genre,
                   ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
            GROUP BY c.genre ORDER BY watch_hours DESC
        """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/language-split-filtered")
async def get_language_split_filtered(
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Language split optionally filtered by subscriber state."""
    if state:
        result = await db.execute(text("""
            SELECT c.language,
                   COUNT(DISTINCT w.subscriber_id) AS viewers,
                   ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            JOIN analytics.dim_subscribers s ON s.subscriber_id = w.subscriber_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
              AND s.state = :state
            GROUP BY c.language ORDER BY watch_hours DESC
        """), {"state": state})
    else:
        result = await db.execute(text("""
            SELECT c.language,
                   COUNT(DISTINCT w.subscriber_id) AS viewers,
                   ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
            GROUP BY c.language ORDER BY watch_hours DESC
        """))
    return {"data": [dict(r) for r in result.mappings().all()]}


# ── Tier 3: India-Specific Endpoints ──


@router.get("/language-preference")
async def get_language_preference(db: AsyncSession = Depends(get_db)):
    """Subscriber language_pref distribution and content-language match rate."""
    result = await db.execute(text("""
        WITH pref AS (
            SELECT language_pref, COUNT(*) AS subscribers
            FROM analytics.dim_subscribers
            WHERE is_active = TRUE AND language_pref IS NOT NULL
            GROUP BY language_pref
            ORDER BY subscribers DESC
        ),
        match_data AS (
            SELECT
                COUNT(*) AS total_sessions,
                COUNT(*) FILTER (WHERE s.language_pref = c.language) AS matched_sessions
            FROM analytics.fact_watch_sessions w
            JOIN analytics.dim_subscribers s ON s.subscriber_id = w.subscriber_id
            JOIN analytics.dim_content c ON c.content_id = w.content_id
            WHERE w.started_at >= NOW() - INTERVAL '30 days'
              AND s.language_pref IS NOT NULL
        )
        SELECT
            (SELECT json_agg(row_to_json(pref)) FROM pref) AS preferences,
            (SELECT total_sessions FROM match_data) AS total_sessions,
            (SELECT matched_sessions FROM match_data) AS matched_sessions,
            (SELECT ROUND(matched_sessions::NUMERIC / NULLIF(total_sessions, 0) * 100, 1) FROM match_data) AS match_rate_pct
    """))
    row = result.mappings().first()
    import json as _json
    prefs = row["preferences"] if row else None
    if isinstance(prefs, str):
        prefs = _json.loads(prefs)
    return {
        "preferences": prefs or [],
        "total_sessions": row["total_sessions"] if row else 0,
        "matched_sessions": row["matched_sessions"] if row else 0,
        "match_rate_pct": float(row["match_rate_pct"]) if row and row["match_rate_pct"] else 0,
    }


@router.get("/language-match")
async def get_language_match(db: AsyncSession = Depends(get_db)):
    """Content language vs subscriber preferred language matrix."""
    result = await db.execute(text("""
        SELECT s.language_pref, c.language AS content_language,
               COUNT(*) AS sessions,
               ROUND(SUM(w.watch_duration_sec) / 3600.0, 1) AS watch_hours
        FROM analytics.fact_watch_sessions w
        JOIN analytics.dim_subscribers s ON s.subscriber_id = w.subscriber_id
        JOIN analytics.dim_content c ON c.content_id = w.content_id
        WHERE w.started_at >= NOW() - INTERVAL '30 days'
          AND s.language_pref IS NOT NULL
        GROUP BY s.language_pref, c.language
        ORDER BY watch_hours DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/city-distribution")
async def get_city_distribution(db: AsyncSession = Depends(get_db)):
    """Top 15 cities by active subscribers with watch hours and revenue."""
    result = await db.execute(text("""
        SELECT s.city,
               COUNT(DISTINCT s.subscriber_id) AS subscribers,
               COALESCE(ROUND(SUM(w.watch_duration_sec) / 3600.0, 1), 0) AS watch_hours,
               COALESCE(ROUND(SUM(p.amount_inr)::NUMERIC, 0), 0) AS revenue_inr
        FROM analytics.dim_subscribers s
        LEFT JOIN analytics.fact_watch_sessions w ON w.subscriber_id = s.subscriber_id
            AND w.started_at >= NOW() - INTERVAL '30 days'
        LEFT JOIN analytics.fact_payments p ON p.subscriber_id = s.subscriber_id
            AND p.status = 'success' AND p.paid_at >= DATE_TRUNC('month', NOW())
        WHERE s.is_active = TRUE AND s.city IS NOT NULL
        GROUP BY s.city
        ORDER BY subscribers DESC
        LIMIT 15
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


@router.get("/sustainability")
async def get_sustainability(db: AsyncSession = Depends(get_db)):
    """Estimated CO2 savings from SD-default streaming (30d)."""
    result = await db.execute(text("""
        SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1) AS watch_hours_30d
        FROM analytics.fact_watch_sessions
        WHERE started_at >= NOW() - INTERVAL '30 days'
    """))
    row = result.mappings().first()
    hours = float(row["watch_hours_30d"] or 0) if row else 0
    hd_gb_per_hour = 3.0
    sd_gb_per_hour = 0.7
    kwh_per_gb = 0.015
    co2_per_kwh_kg = 0.82
    gb_saved = hours * (hd_gb_per_hour - sd_gb_per_hour)
    kwh_saved = gb_saved * kwh_per_gb
    co2_saved_kg = kwh_saved * co2_per_kwh_kg
    trees_equiv = round(co2_saved_kg / 21.77, 1)
    return {
        "watch_hours_30d": hours,
        "estimated_gb_saved": round(gb_saved, 1),
        "estimated_kg_co2_saved": round(co2_saved_kg, 2),
        "trees_equivalent": trees_equiv,
        "disclaimer": "Estimate based on industry averages for HD vs SD bitrate, grid carbon intensity, and tree absorption rates. Actual values vary by CDN, codec, and region.",
    }


@router.get("/affordability")
async def get_affordability(db: AsyncSession = Depends(get_db)):
    """ARPU by state and platform-wide minutes per rupee."""
    result = await db.execute(text("""
        SELECT s.state,
               ROUND(SUM(p.amount_inr)::NUMERIC / NULLIF(COUNT(DISTINCT p.subscriber_id), 0), 0) AS arpu_inr,
               ROUND(SUM(w.watch_duration_sec) / 60.0 / NULLIF(SUM(p.amount_inr), 0), 2) AS min_per_rupee
        FROM analytics.dim_subscribers s
        JOIN analytics.fact_payments p ON p.subscriber_id = s.subscriber_id AND p.status = 'success'
        LEFT JOIN analytics.fact_watch_sessions w ON w.subscriber_id = s.subscriber_id
            AND w.started_at >= NOW() - INTERVAL '30 days'
        WHERE s.state IS NOT NULL
        GROUP BY s.state
        ORDER BY arpu_inr DESC NULLS LAST
    """))
    rows = [dict(r) for r in result.mappings().all()]
    total_result = await db.execute(text("""
        SELECT ROUND(SUM(w.watch_duration_sec) / 60.0 / NULLIF(SUM(p.amount_inr), 0), 2) AS platform_min_per_rupee
        FROM analytics.fact_payments p
        JOIN analytics.fact_watch_sessions w ON w.subscriber_id = p.subscriber_id
            AND w.started_at >= NOW() - INTERVAL '30 days'
        WHERE p.status = 'success'
    """))
    total_row = total_result.mappings().first()
    return {
        "data": rows,
        "platform_min_per_rupee": float(total_row["platform_min_per_rupee"] or 0) if total_row else 0,
    }


@router.get("/plan-by-state")
async def get_plan_by_state(db: AsyncSession = Depends(get_db)):
    """Plan distribution by state (top 10 states)."""
    result = await db.execute(text("""
        WITH top_states AS (
            SELECT state FROM analytics.dim_subscribers
            WHERE is_active = TRUE AND state IS NOT NULL
            GROUP BY state ORDER BY COUNT(*) DESC LIMIT 10
        )
        SELECT s.state, s.plan_name, COUNT(*) AS subscribers
        FROM analytics.dim_subscribers s
        WHERE s.is_active = TRUE AND s.state IN (SELECT state FROM top_states)
        GROUP BY s.state, s.plan_name
        ORDER BY s.state, subscribers DESC
    """))
    return {"data": [dict(r) for r in result.mappings().all()]}


# ── Tier 4: WoW Comparison ──


@router.get("/ott-summary-wow")
async def get_ott_summary_wow(db: AsyncSession = Depends(get_db)):
    """Current vs previous week summary for trend comparison."""
    result = await db.execute(text("""
        SELECT
            (SELECT COUNT(*) FROM analytics.dim_subscribers WHERE is_active = TRUE) AS subscribers_current,
            0 AS subscribers_prev,
            (SELECT COUNT(DISTINCT subscriber_id)
             FROM analytics.fact_app_events
             WHERE event_type = 'app_open' AND occurred_at >= NOW() - INTERVAL '7 days') AS dau_current,
            (SELECT COUNT(DISTINCT subscriber_id)
             FROM analytics.fact_app_events
             WHERE event_type = 'app_open'
               AND occurred_at >= NOW() - INTERVAL '14 days'
               AND occurred_at < NOW() - INTERVAL '7 days') AS dau_prev,
            (SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1)
             FROM analytics.fact_watch_sessions
             WHERE started_at >= NOW() - INTERVAL '7 days') AS watch_hours_current,
            (SELECT ROUND(SUM(watch_duration_sec) / 3600.0, 1)
             FROM analytics.fact_watch_sessions
             WHERE started_at >= NOW() - INTERVAL '14 days'
               AND started_at < NOW() - INTERVAL '7 days') AS watch_hours_prev,
            (SELECT ROUND(SUM(amount_inr)::NUMERIC, 0)
             FROM analytics.fact_payments
             WHERE status = 'success' AND paid_at >= NOW() - INTERVAL '7 days') AS revenue_current,
            (SELECT ROUND(SUM(amount_inr)::NUMERIC, 0)
             FROM analytics.fact_payments
             WHERE status = 'success'
               AND paid_at >= NOW() - INTERVAL '14 days'
               AND paid_at < NOW() - INTERVAL '7 days') AS revenue_prev
    """))
    row = result.mappings().first()
    if not row:
        return {}
    d = dict(row)
    for k, v in d.items():
        if v is None:
            d[k] = 0
        elif not isinstance(v, (int, float)):
            d[k] = float(v)
    def pct(curr, prev):
        if not prev:
            return 0
        return round((curr - prev) / prev * 100, 1)
    d["subscribers_trend"] = pct(d["subscribers_current"], d["subscribers_prev"]) if d["subscribers_prev"] else 0
    d["dau_trend"] = pct(d["dau_current"], d["dau_prev"])
    d["watch_hours_trend"] = pct(d["watch_hours_current"], d["watch_hours_prev"])
    d["revenue_trend"] = pct(d["revenue_current"], d["revenue_prev"])
    return d
