import pytest
import pandas as pd
from app.pipeline.transformer import (
    transform_content,
    transform_ott_subscribers,
    transform_watch_sessions,
    transform_app_events,
    transform_payments,
)


class TestTransformContent:
    def test_renames_id_to_content_id(self):
        df = pd.DataFrame([{
            "id": "c01",
            "title": "Test Movie",
            "genre": "Action",
            "language": "Hindi",
            "content_type": "movie",
            "duration_min": 120,
            "release_date": "2024-01-01",
        }])
        result = transform_content(df)
        assert "content_id" in result.columns
        assert result.iloc[0]["content_id"] == "c01"

    def test_strips_whitespace(self):
        df = pd.DataFrame([{
            "id": "c02",
            "title": "  Padded Title  ",
            "genre": " Drama ",
            "language": " Tamil ",
            "content_type": " series ",
            "duration_min": 40,
            "release_date": "2024-06-01",
        }])
        result = transform_content(df)
        assert result.iloc[0]["title"] == "Padded Title"
        assert result.iloc[0]["genre"] == "Drama"
        assert result.iloc[0]["language"] == "Tamil"

    def test_drops_missing_id(self):
        df = pd.DataFrame([{
            "id": None,
            "title": "No ID",
            "genre": "Action",
            "language": "Hindi",
            "content_type": "movie",
            "duration_min": 100,
            "release_date": "2024-01-01",
        }])
        result = transform_content(df)
        assert len(result) == 0

    def test_missing_columns_raises(self):
        df = pd.DataFrame([{"id": "c01", "title": "Test"}])
        with pytest.raises(ValueError, match="missing columns"):
            transform_content(df)


class TestTransformSubscribers:
    def test_renames_columns(self):
        df = pd.DataFrame([{
            "id": "s01",
            "email": "test@test.com",
            "plan": "premium",
            "signup_date": "2024-01-01",
            "is_active": True,
        }])
        result = transform_ott_subscribers(df)
        assert "subscriber_id" in result.columns
        assert "plan_name" in result.columns

    def test_lowercases_email_and_plan(self):
        df = pd.DataFrame([{
            "id": "s02",
            "email": "UPPER@TEST.COM",
            "plan": "Premium",
            "signup_date": "2024-02-01",
            "is_active": True,
        }])
        result = transform_ott_subscribers(df)
        assert result.iloc[0]["email"] == "upper@test.com"
        assert result.iloc[0]["plan_name"] == "premium"


class TestTransformPayments:
    def test_basic_transform(self):
        df = pd.DataFrame([{
            "subscriber_id": "s01",
            "amount_inr": "499.00",
            "plan": "Premium",
            "status": "Success",
            "paid_at": "2024-06-01T10:00:00Z",
        }])
        result = transform_payments(df)
        assert len(result) == 1
        assert result.iloc[0]["plan"] == "premium"
        assert result.iloc[0]["status"] == "success"
        assert result.iloc[0]["amount_inr"] == 499.0

    def test_drops_missing_paid_at(self):
        df = pd.DataFrame([{
            "subscriber_id": "s01",
            "amount_inr": 149,
            "plan": "mobile",
            "status": "success",
            "paid_at": None,
        }])
        result = transform_payments(df)
        assert len(result) == 0


class TestTransformWatchSessions:
    def test_basic_transform(self):
        df = pd.DataFrame([{
            "subscriber_id": "s01",
            "content_id": "c01",
            "watch_duration_sec": 3600,
            "device": "Mobile",
            "started_at": "2024-06-01T10:00:00Z",
            "completed": True,
        }])
        result = transform_watch_sessions(df)
        assert len(result) == 1
        assert result.iloc[0]["device"] == "mobile"


class TestTransformAppEvents:
    def test_basic_transform(self):
        df = pd.DataFrame([{
            "subscriber_id": "s01",
            "event_type": " App_Open ",
            "created_at": "2024-06-01T10:00:00Z",
        }])
        result = transform_app_events(df)
        assert len(result) == 1
        assert result.iloc[0]["event_type"] == "app_open"
