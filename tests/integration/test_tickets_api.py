from datetime import timedelta

from fastapi.testclient import TestClient

from app.core.time_provider import FrozenTimeProvider


def test_register_entry_returns_created_ticket_and_occupies_spot(
    client: TestClient,
) -> None:
    # Arrange
    payload = {"license_plate": "kr 12345", "spot_type": "STANDARD"}

    # Act
    response = client.post("/api/tickets/entry", json=payload)

    # Assert
    assert response.status_code == 201
    ticket = response.json()
    assert ticket["license_plate"] == "KR12345"
    assert ticket["spot_type"] == "STANDARD"
    assert ticket["status"] == "ACTIVE"
    assert ticket["ticket_code"].startswith("TCK-")
    assert ticket["spot"]["status"] == "OCCUPIED"


def test_register_entry_rejects_duplicate_active_plate_with_409(
    client: TestClient,
) -> None:
    # Arrange
    payload = {"license_plate": "KR54321", "spot_type": "STANDARD"}
    client.post("/api/tickets/entry", json=payload)

    # Act
    response = client.post("/api/tickets/entry", json=payload)

    # Assert
    assert response.status_code == 409
    assert response.json()["error_code"] == "DUPLICATE_ACTIVE_TICKET"


def test_register_entry_rejects_invalid_plate_with_400(client: TestClient) -> None:
    # Arrange
    payload = {"license_plate": "@@@!", "spot_type": "STANDARD"}

    # Act
    response = client.post("/api/tickets/entry", json=payload)

    # Assert
    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_LICENSE_PLATE"


def test_register_entry_returns_409_when_spot_type_is_full(
    client: TestClient,
) -> None:
    # Arrange
    for index in range(1, 5):
        client.post(
            "/api/tickets/entry",
            json={"license_plate": f"VIP00{index}", "spot_type": "VIP"},
        )

    # Act
    response = client.post(
        "/api/tickets/entry",
        json={"license_plate": "VIP005", "spot_type": "VIP"},
    )

    # Assert
    assert response.status_code == 409
    assert response.json()["error_code"] == "NO_SPOTS_AVAILABLE"


def test_register_entry_returns_422_for_unknown_spot_type(
    client: TestClient,
) -> None:
    # Arrange
    payload = {"license_plate": "KR77777", "spot_type": "HELICOPTER"}

    # Act
    response = client.post("/api/tickets/entry", json=payload)

    # Assert
    assert response.status_code == 422


def test_calculate_fee_after_advancing_time_returns_expected_amount(
    client: TestClient, frozen_time: FrozenTimeProvider
) -> None:
    # Arrange
    entry_response = client.post(
        "/api/tickets/entry",
        json={"license_plate": "GD11111", "spot_type": "ELECTRIC"},
    )
    ticket_id = entry_response.json()["id"]
    frozen_time.advance(timedelta(hours=2, minutes=15))

    # Act
    response = client.get(f"/api/tickets/{ticket_id}/calculate")

    # Assert
    assert response.status_code == 200
    preview = response.json()
    assert preview["grace_period_applied"] is False
    assert preview["charged_hours"] == 3
    assert preview["estimated_fee"] == "24.00"


def test_calculate_fee_returns_404_for_missing_ticket(client: TestClient) -> None:
    # Arrange
    missing_ticket_id = 99999

    # Act
    response = client.get(f"/api/tickets/{missing_ticket_id}/calculate")

    # Assert
    assert response.status_code == 404
    assert response.json()["error_code"] == "TICKET_NOT_FOUND"


def test_pay_ticket_marks_paid_records_payment_and_frees_spot(
    client: TestClient, frozen_time: FrozenTimeProvider
) -> None:
    # Arrange
    entry_response = client.post(
        "/api/tickets/entry",
        json={"license_plate": "PO22222", "spot_type": "VIP"},
    )
    ticket_id = entry_response.json()["id"]
    frozen_time.advance(timedelta(hours=1, minutes=30))

    # Act
    response = client.post(
        f"/api/tickets/{ticket_id}/pay",
        json={"payment_method": "CARD"},
    )

    # Assert
    assert response.status_code == 200
    receipt = response.json()
    assert receipt["total_amount"] == 24.0
    assert receipt["payment"]["payment_method"] == "CARD"
    assert receipt["payment"]["amount"] == 24.0
    occupied = client.get("/api/spots?status=OCCUPIED").json()
    assert len(occupied) == 0


def test_pay_ticket_returns_409_when_ticket_already_paid(
    client: TestClient, frozen_time: FrozenTimeProvider
) -> None:
    # Arrange
    entry_response = client.post(
        "/api/tickets/entry",
        json={"license_plate": "PO33333", "spot_type": "STANDARD"},
    )
    ticket_id = entry_response.json()["id"]
    frozen_time.advance(timedelta(minutes=30))
    client.post(f"/api/tickets/{ticket_id}/pay", json={"payment_method": "CASH"})

    # Act
    response = client.post(
        f"/api/tickets/{ticket_id}/pay", json={"payment_method": "CASH"}
    )

    # Assert
    assert response.status_code == 409
    assert response.json()["error_code"] == "TICKET_ALREADY_PAID"


def test_full_parking_lifecycle_updates_history_and_revenue(
    client: TestClient, frozen_time: FrozenTimeProvider
) -> None:
    # Arrange
    initial_free = client.get("/api/spots/stats").json()["free"]
    entry_response = client.post(
        "/api/tickets/entry",
        json={"license_plate": "WA90909", "spot_type": "STANDARD"},
    )
    ticket_id = entry_response.json()["id"]
    assert client.get("/api/spots/stats").json()["occupied"] == 1
    assert len(client.get("/api/tickets/active").json()) == 1
    frozen_time.advance(timedelta(hours=2, minutes=5))

    # Act
    pay_response = client.post(
        f"/api/tickets/{ticket_id}/pay",
        json={"payment_method": "APP"},
    )
    history_response = client.get("/api/tickets/history")
    revenue_response = client.get("/api/stats/revenue")
    final_stats = client.get("/api/spots/stats").json()

    # Assert
    assert pay_response.status_code == 200
    assert pay_response.json()["total_amount"] == 15.0
    assert final_stats["free"] == initial_free
    assert final_stats["occupied"] == 0
    assert len(client.get("/api/tickets/active").json()) == 0
    history = history_response.json()
    assert len(history) == 1
    assert history[0]["license_plate"] == "WA90909"
    assert history[0]["status"] == "PAID"
    revenue = revenue_response.json()
    assert revenue["total_revenue"] == 15.0
    assert revenue["payment_count"] == 1
    assert revenue["completed_tickets"] == 1
    assert revenue["revenue_by_method"] == {"APP": 15.0}
