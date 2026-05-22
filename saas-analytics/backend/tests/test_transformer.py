import pytest
import pandas as pd
from datetime import date

from app.pipeline.transformer import (
    transform_users,
    transform_subscriptions,
    transform_events,
    compute_mrr_movements,
)


class TestTransformUsers:
    def test_normalizes_emails(self):
        df = pd.DataFrame({
            "external_id": ["u1", "u2"],
            "email": [" Alice@Example.COM ", "bob@test.com"],
            "signup_date": ["2024-01-15", "2024-02-20"],
        })
        result = transform_users(df)
        assert result["email"].iloc[0] == "alice@example.com"
        assert result["email"].iloc[1] == "bob@test.com"

    def test_defaults_plan_to_free(self):
        df = pd.DataFrame({
            "external_id": ["u1"],
            "email": ["a@b.com"],
            "signup_date": ["2024-01-01"],
        })
        result = transform_users(df)
        assert result["plan_name"].iloc[0] == "free"

    def test_drops_missing_required_fields(self):
        df = pd.DataFrame({
            "external_id": ["u1", None],
            "email": ["a@b.com", "c@d.com"],
            "signup_date": ["2024-01-01", "2024-02-01"],
        })
        result = transform_users(df)
        assert len(result) == 1

    def test_deduplicates_by_external_id(self):
        df = pd.DataFrame({
            "external_id": ["u1", "u1"],
            "email": ["a@b.com", "a2@b.com"],
            "signup_date": ["2024-01-01", "2024-02-01"],
        })
        result = transform_users(df)
        assert len(result) == 1

    def test_raises_on_missing_columns(self):
        df = pd.DataFrame({"name": ["test"]})
        with pytest.raises(ValueError, match="missing columns"):
            transform_users(df)


class TestTransformSubscriptions:
    def test_zeros_negative_mrr(self):
        df = pd.DataFrame({
            "mrr": [-50.0],
            "status": ["active"],
            "start_date": ["2024-01-01"],
        })
        result = transform_subscriptions(df)
        assert result["mrr"].iloc[0] == 0.0

    def test_normalizes_status(self):
        df = pd.DataFrame({
            "mrr": [99.0],
            "status": [" Active "],
            "start_date": ["2024-01-01"],
        })
        result = transform_subscriptions(df)
        assert result["status"].iloc[0] == "active"


class TestTransformEvents:
    def test_deduplicates_events(self):
        df = pd.DataFrame({
            "user_id": ["u1", "u1"],
            "event_type": ["login", "login"],
            "occurred_at": ["2024-01-01T10:00:00Z", "2024-01-01T10:00:00Z"],
        })
        result = transform_events(df)
        assert len(result) == 1


class TestComputeMRRMovements:
    def test_active_generates_new_mrr(self):
        df = pd.DataFrame({
            "user_id": ["u1"],
            "mrr": [99.0],
            "status": ["active"],
            "start_date": [date(2024, 1, 1)],
            "cancelled_at": [None],
        })
        result = compute_mrr_movements(df)
        assert len(result) == 1
        assert result["event_type"].iloc[0] == "new_mrr"
        assert result["mrr_delta"].iloc[0] == 99.0

    def test_cancelled_generates_churn(self):
        df = pd.DataFrame({
            "user_id": ["u1"],
            "mrr": [49.0],
            "status": ["cancelled"],
            "start_date": [date(2024, 1, 1)],
            "cancelled_at": ["2024-03-15"],
        })
        result = compute_mrr_movements(df)
        assert len(result) == 1
        assert result["event_type"].iloc[0] == "churn"
        assert result["mrr_delta"].iloc[0] == -49.0
