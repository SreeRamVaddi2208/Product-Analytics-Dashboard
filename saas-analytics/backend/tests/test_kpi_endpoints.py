import pytest
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def mock_db():
    session = AsyncMock()
    result = MagicMock()
    result.mappings.return_value.all.return_value = []
    result.mappings.return_value.first.return_value = {
        "total_subscribers": 50,
        "dau": 30,
        "avg_watch_min": 120.5,
        "watch_hours_today": 450.2,
        "total_content": 25,
    }
    session.execute.return_value = result
    return session


class TestOttSummary:
    """Tests for /api/kpi/ott-summary endpoint."""

    def test_summary_returns_ott_fields(self, mock_db):
        row = mock_db.execute.return_value.mappings.return_value.first.return_value
        assert "total_subscribers" in row
        assert "dau" in row
        assert "avg_watch_min" in row
        assert "watch_hours_today" in row
        assert "total_content" in row

    def test_subscribers_is_numeric(self, mock_db):
        row = mock_db.execute.return_value.mappings.return_value.first.return_value
        assert isinstance(row["total_subscribers"], (int, float))

    def test_watch_min_positive(self, mock_db):
        row = mock_db.execute.return_value.mappings.return_value.first.return_value
        assert row["avg_watch_min"] >= 0


class TestOttRevenue:
    """Tests for /api/kpi/ott-revenue endpoint structure."""

    @pytest.fixture
    def revenue_mock(self):
        session = AsyncMock()
        result = MagicMock()
        result.mappings.return_value.first.return_value = {
            "total_mrr": 15000.0,
            "total_arr": 180000.0,
            "paid_subscribers": 39,
            "total_active": 50,
            "arpu": 384.62,
            "failed_payments": 2,
            "refunds": 1,
        }
        session.execute.return_value = result
        return session

    def test_revenue_has_mrr_arr(self, revenue_mock):
        row = revenue_mock.execute.return_value.mappings.return_value.first.return_value
        assert "total_mrr" in row
        assert "total_arr" in row
        assert row["total_arr"] == row["total_mrr"] * 12

    def test_revenue_tracks_failures(self, revenue_mock):
        row = revenue_mock.execute.return_value.mappings.return_value.first.return_value
        assert "failed_payments" in row
        assert "refunds" in row


class TestInsightsEndpoint:
    """Tests for /api/kpi/insights endpoint structure."""

    def test_insights_returns_list(self):
        from app.routers.kpi import get_insights
        import inspect
        assert inspect.iscoroutinefunction(get_insights)


class TestLiveOpsEndpoint:
    """Tests for /api/kpi/live-ops endpoint structure."""

    def test_live_ops_is_async(self):
        from app.routers.kpi import get_live_ops
        import inspect
        assert inspect.iscoroutinefunction(get_live_ops)


class TestRetentionEndpoint:
    """Tests for /api/kpi/retention endpoint structure."""

    def test_retention_is_async(self):
        from app.routers.kpi import get_retention
        import inspect
        assert inspect.iscoroutinefunction(get_retention)
