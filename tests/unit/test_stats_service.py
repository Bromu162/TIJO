from unittest.mock import MagicMock

from app.models.enums import SpotStatus, SpotType
from app.services.stats_service import StatsService


def test_occupancy_summary_calculates_totals_and_rate() -> None:
    # Arrange
    spot_repo = MagicMock()
    ticket_repo = MagicMock()
    payment_repo = MagicMock()

    spot_repo.list_all.return_value = [object()] * 10
    spot_repo.count_by_status.return_value = 3
    spot_repo.list_by_type.side_effect = lambda spot_type: (
        [object()] * 4 if spot_type == SpotType.STANDARD else [object()] * 2
    )
    spot_repo.count_by_type_and_status.side_effect = lambda spot_type, status: (
        2 if spot_type == SpotType.STANDARD and status == SpotStatus.OCCUPIED else 1
        if spot_type == SpotType.VIP and status == SpotStatus.OCCUPIED
        else 0
    )
    service = StatsService(spot_repo, ticket_repo, payment_repo)

    # Act
    summary = service.occupancy_summary()

    # Assert
    assert summary["total_spots"] == 10
    assert summary["occupied"] == 3
    assert summary["free"] == 7
    assert summary["occupancy_rate_percent"] == 30.0
    assert summary["by_type"]["STANDARD"] == {"total": 4, "occupied": 2, "free": 2}
    assert summary["by_type"]["VIP"] == {"total": 2, "occupied": 1, "free": 1}


def test_revenue_summary_aggregates_payments_and_completed_tickets() -> None:
    # Arrange
    spot_repo = MagicMock()
    ticket_repo = MagicMock()
    payment_repo = MagicMock()

    payment_repo.total_revenue.return_value = 142.5
    payment_repo.revenue_by_method.return_value = {"CARD": 100.0, "CASH": 42.5}
    payment_repo.count_payments.return_value = 5
    ticket_repo.list_history.return_value = [object()] * 6
    service = StatsService(spot_repo, ticket_repo, payment_repo)

    # Act
    summary = service.revenue_summary()

    # Assert
    assert summary["total_revenue"] == 142.5
    assert summary["payment_count"] == 5
    assert summary["completed_tickets"] == 6
    assert summary["revenue_by_method"] == {"CARD": 100.0, "CASH": 42.5}
