import logging
from datetime import datetime

import pandas as pd

logger = logging.getLogger(__name__)


def transform_users(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize user records for dim_users table."""
    required = {"external_id", "email", "signup_date"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Users data missing columns: {missing}")

    df = df.copy()
    df["email"] = df["email"].str.strip().str.lower()
    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce").dt.date
    if "plan_name" not in df.columns:
        df["plan_name"] = "free"
    df["plan_name"] = df["plan_name"].fillna("free").astype(str).str.lower()
    df["is_active"] = df.get("is_active", True)
    df["is_active"] = df["is_active"].fillna(True).astype(bool)
    df = df.dropna(subset=["external_id", "email", "signup_date"])
    df = df.drop_duplicates(subset=["external_id"])

    logger.info(f"Transformed {len(df)} user records.")
    return df


def transform_subscriptions(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize subscription records for fact_subscriptions."""
    df = df.copy()
    df["mrr"] = pd.to_numeric(df.get("mrr", 0), errors="coerce").fillna(0).round(2)
    df["status"] = df.get("status", "active").str.strip().str.lower()
    df["start_date"] = pd.to_datetime(df.get("start_date"), errors="coerce").dt.date
    if "end_date" in df.columns:
        df["end_date"] = pd.to_datetime(df["end_date"], errors="coerce").dt.date
    else:
        df["end_date"] = None
    if "cancelled_at" in df.columns:
        df["cancelled_at"] = pd.to_datetime(df["cancelled_at"], errors="coerce")
    else:
        df["cancelled_at"] = None
    if "billing_cycle" not in df.columns:
        df["billing_cycle"] = "monthly"
    df["billing_cycle"] = df["billing_cycle"].fillna("monthly").astype(str).str.lower()

    df.loc[df["mrr"] < 0, "mrr"] = 0.0

    df = df.dropna(subset=["mrr", "start_date"])
    logger.info(f"Transformed {len(df)} subscription records.")
    return df


def transform_events(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize product event records for fact_events."""
    df = df.copy()
    df["event_type"] = df.get("event_type", "unknown").str.strip().str.lower()
    df["occurred_at"] = pd.to_datetime(df.get("occurred_at"), errors="coerce", utc=True)
    df["feature_name"] = df.get("feature_name", pd.Series(dtype=str)).str.strip().str.lower()
    df = df.dropna(subset=["user_id", "event_type", "occurred_at"])
    df = df.drop_duplicates(subset=["user_id", "event_type", "occurred_at"])

    logger.info(f"Transformed {len(df)} event records.")
    return df


def compute_mrr_movements(df_subscriptions: pd.DataFrame) -> pd.DataFrame:
    """Derive MRR movement events from subscription history."""
    movements = []

    uid_col = "user_id" if "user_id" in df_subscriptions.columns else "external_id"

    for _, row in df_subscriptions.iterrows():
        if row.get("status") == "active":
            movements.append({
                "user_id": row[uid_col],
                "event_type": "new_mrr",
                "mrr_delta": row["mrr"],
                "occurred_date": row.get("start_date", datetime.today().date()),
            })
        elif row.get("status") == "cancelled" and row.get("cancelled_at"):
            movements.append({
                "user_id": row[uid_col],
                "event_type": "churn",
                "mrr_delta": -abs(row["mrr"]),
                "occurred_date": pd.to_datetime(row["cancelled_at"]).date(),
            })

    return pd.DataFrame(movements)


# ── OTT Transformers ──


def transform_content(df: pd.DataFrame) -> pd.DataFrame:
    required = {"id", "title", "genre", "language", "content_type", "duration_min"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Content data missing columns: {missing}")

    df = df.copy()
    df = df.rename(columns={"id": "content_id"})
    df["title"] = df["title"].str.strip()
    df["genre"] = df["genre"].str.strip()
    df["language"] = df["language"].str.strip()
    df["content_type"] = df["content_type"].str.strip().str.lower()
    df["duration_min"] = pd.to_numeric(df["duration_min"], errors="coerce").fillna(0).astype(int)
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce").dt.date
    df = df.dropna(subset=["content_id", "title"])
    df = df.drop_duplicates(subset=["content_id"])

    logger.info(f"Transformed {len(df)} content records.")
    return df


def transform_ott_subscribers(df: pd.DataFrame) -> pd.DataFrame:
    required = {"id", "email", "plan", "signup_date"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Subscriber data missing columns: {missing}")

    df = df.copy()
    df = df.rename(columns={"id": "subscriber_id", "plan": "plan_name"})
    df["email"] = df["email"].str.strip().str.lower()
    df["plan_name"] = df["plan_name"].str.strip().str.lower()
    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce").dt.date
    df["is_active"] = df.get("is_active", True)
    df["is_active"] = df["is_active"].fillna(True).astype(bool)
    df = df.dropna(subset=["subscriber_id", "email", "signup_date"])
    df = df.drop_duplicates(subset=["subscriber_id"])

    logger.info(f"Transformed {len(df)} subscriber records.")
    return df


def transform_watch_sessions(df: pd.DataFrame) -> pd.DataFrame:
    required = {"subscriber_id", "content_id", "watch_duration_sec"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Watch session data missing columns: {missing}")

    df = df.copy()
    df["watch_duration_sec"] = pd.to_numeric(df["watch_duration_sec"], errors="coerce").fillna(0).astype(int)
    df["started_at"] = pd.to_datetime(df["started_at"], errors="coerce", utc=True)
    df["completed"] = df.get("completed", False).fillna(False).astype(bool)
    df["device"] = df.get("device", pd.Series(dtype=str)).str.strip().str.lower()
    df = df.dropna(subset=["subscriber_id", "content_id", "started_at"])

    logger.info(f"Transformed {len(df)} watch session records.")
    return df


def transform_app_events(df: pd.DataFrame) -> pd.DataFrame:
    required = {"subscriber_id", "event_type", "created_at"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"App event data missing columns: {missing}")

    df = df.copy()
    df["event_type"] = df["event_type"].str.strip().str.lower()
    df["occurred_at"] = pd.to_datetime(df["created_at"], errors="coerce", utc=True)
    df = df.dropna(subset=["subscriber_id", "event_type", "occurred_at"])

    logger.info(f"Transformed {len(df)} app event records.")
    return df


def transform_payments(df: pd.DataFrame) -> pd.DataFrame:
    required = {"subscriber_id", "amount_inr", "plan", "status", "paid_at"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Payment data missing columns: {missing}")

    df = df.copy()
    df["amount_inr"] = pd.to_numeric(df["amount_inr"], errors="coerce").fillna(0).round(2)
    df["plan"] = df["plan"].str.strip().str.lower()
    df["status"] = df["status"].str.strip().str.lower()
    df["paid_at"] = pd.to_datetime(df["paid_at"], errors="coerce", utc=True)
    df = df.dropna(subset=["subscriber_id", "paid_at"])

    logger.info(f"Transformed {len(df)} payment records.")
    return df
