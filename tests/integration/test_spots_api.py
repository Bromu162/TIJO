from fastapi.testclient import TestClient


def test_list_spots_returns_all_seeded_spots(client: TestClient) -> None:
    # Arrange
    expected_total = 24

    # Act
    response = client.get("/api/spots")

    # Assert
    assert response.status_code == 200
    spots = response.json()
    assert len(spots) == expected_total
    assert all(spot["status"] == "FREE" for spot in spots)


def test_list_spots_filters_by_type(client: TestClient) -> None:
    # Arrange
    target_type = "VIP"

    # Act
    response = client.get(f"/api/spots?type={target_type}")

    # Assert
    assert response.status_code == 200
    spots = response.json()
    assert len(spots) == 4
    assert all(spot["spot_type"] == target_type for spot in spots)


def test_list_spots_filters_by_status(client: TestClient) -> None:
    # Arrange
    client.post(
        "/api/tickets/entry",
        json={"license_plate": "KR10001", "spot_type": "STANDARD"},
    )

    # Act
    occupied_response = client.get("/api/spots?status=OCCUPIED")
    free_response = client.get("/api/spots?status=FREE")

    # Assert
    assert occupied_response.status_code == 200
    assert free_response.status_code == 200
    assert len(occupied_response.json()) == 1
    assert len(free_response.json()) == 23


def test_list_spots_filters_by_status_and_type(client: TestClient) -> None:
    # Arrange
    client.post(
        "/api/tickets/entry",
        json={"license_plate": "KR20002", "spot_type": "ELECTRIC"},
    )

    # Act
    response = client.get("/api/spots?status=OCCUPIED&type=ELECTRIC")

    # Assert
    assert response.status_code == 200
    spots = response.json()
    assert len(spots) == 1
    assert spots[0]["spot_type"] == "ELECTRIC"
    assert spots[0]["status"] == "OCCUPIED"


def test_occupancy_stats_reflects_initial_and_occupied_state(
    client: TestClient,
) -> None:
    # Arrange
    client.post(
        "/api/tickets/entry",
        json={"license_plate": "KR30003", "spot_type": "VIP"},
    )
    client.post(
        "/api/tickets/entry",
        json={"license_plate": "KR30004", "spot_type": "STANDARD"},
    )

    # Act
    response = client.get("/api/spots/stats")

    # Assert
    assert response.status_code == 200
    stats = response.json()
    assert stats["total_spots"] == 24
    assert stats["occupied"] == 2
    assert stats["free"] == 22
    assert stats["occupancy_rate_percent"] == 8.3
    assert stats["by_type"]["VIP"] == {"total": 4, "occupied": 1, "free": 3}
    assert stats["by_type"]["STANDARD"] == {"total": 12, "occupied": 1, "free": 11}


def test_get_pricing_returns_all_spot_type_rates_and_grace_period(
    client: TestClient,
) -> None:
    # Arrange
    expected_types = {"STANDARD", "VIP", "ELECTRIC", "DISABLED"}

    # Act
    response = client.get("/api/pricing")

    # Assert
    assert response.status_code == 200
    payload = response.json()
    assert payload["grace_period_minutes"] == 15
    returned_types = {rate["spot_type"] for rate in payload["rates"]}
    assert returned_types == expected_types
