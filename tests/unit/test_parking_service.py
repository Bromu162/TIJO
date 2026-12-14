from datetime import timedelta
from unittest.mock import MagicMock

import pytest

from app.core.exceptions import (
    DuplicateActiveTicketException,
    InvalidLicensePlateException,
    NoSpotsAvailableException,
    TicketAlreadyPaidException,
    TicketNotFoundException,
)
from app.core.time_provider import FrozenTimeProvider
from app.models.enums import PaymentMethod, SpotStatus, SpotType, TicketStatus
from app.models.spot import Spot
from app.models.ticket import Ticket
from app.services.parking_service import ParkingService
from app.services.pricing.calculator import PricingCalculator


@pytest.fixture
def spot_repo() -> MagicMock:
    return MagicMock()


@pytest.fixture
def ticket_repo() -> MagicMock:
    return MagicMock()


@pytest.fixture
def payment_repo() -> MagicMock:
    return MagicMock()


@pytest.fixture
def parking_service(
    spot_repo: MagicMock,
    ticket_repo: MagicMock,
    payment_repo: MagicMock,
    frozen_time: FrozenTimeProvider,
) -> ParkingService:
    calculator = PricingCalculator(frozen_time)
    return ParkingService(
        spot_repo=spot_repo,
        ticket_repo=ticket_repo,
        payment_repo=payment_repo,
        pricing_calculator=calculator,
        time_provider=frozen_time,
    )


def test_register_entry_creates_active_ticket_and_occupies_spot(
    parking_service: ParkingService,
    spot_repo: MagicMock,
    ticket_repo: MagicMock,
    frozen_time: FrozenTimeProvider,
) -> None:
    # Arrange
    free_spot = Spot(
        id=1,
        spot_number="S-01",
        spot_type=SpotType.STANDARD,
        status=SpotStatus.FREE,
        floor=0,
        created_at=frozen_time.now(),
    )
    ticket_repo.get_active_by_plate.return_value = None
    spot_repo.list_free_by_type.return_value = [free_spot]

    def assign_id_on_save(ticket: Ticket) -> Ticket:
        ticket.id = 7
        return ticket

    ticket_repo.save.side_effect = assign_id_on_save
    ticket_repo.update.side_effect = lambda ticket: ticket

    # Act
    created = parking_service.register_entry("kr-12345", SpotType.STANDARD)

    # Assert
    assert created.license_plate == "KR12345"
    assert created.spot_id == 1
    assert created.status == TicketStatus.ACTIVE
    assert created.ticket_code == "TCK-20261214-0007"
    spot_repo.set_status.assert_called_once_with(free_spot, SpotStatus.OCCUPIED)


def test_register_entry_raises_when_license_plate_is_invalid(
    parking_service: ParkingService,
) -> None:
    # Arrange
    invalid_plate = "!!!"

    # Act
    with pytest.raises(InvalidLicensePlateException) as error_info:
        parking_service.register_entry(invalid_plate, SpotType.STANDARD)

    # Assert
    assert "invalid" in str(error_info.value).lower()


def test_register_entry_raises_when_duplicate_active_ticket_exists(
    parking_service: ParkingService,
    ticket_repo: MagicMock,
) -> None:
    # Arrange
    ticket_repo.get_active_by_plate.return_value = Ticket(
        id=1,
        ticket_code="TCK-20261214-0001",
        license_plate="KR12345",
        spot_id=1,
        spot_type=SpotType.STANDARD,
        status=TicketStatus.ACTIVE,
    )

    # Act
    with pytest.raises(DuplicateActiveTicketException) as error_info:
        parking_service.register_entry("KR12345", SpotType.STANDARD)

    # Assert
    assert "KR12345" in str(error_info.value)


def test_register_entry_raises_when_no_free_spots_available(
    parking_service: ParkingService,
    spot_repo: MagicMock,
    ticket_repo: MagicMock,
) -> None:
    # Arrange
    ticket_repo.get_active_by_plate.return_value = None
    spot_repo.list_free_by_type.return_value = []

    # Act
    with pytest.raises(NoSpotsAvailableException) as error_info:
        parking_service.register_entry("KR99999", SpotType.VIP)

    # Assert
    assert "VIP" in str(error_info.value)


def test_calculate_fee_raises_when_ticket_not_found(
    parking_service: ParkingService,
    ticket_repo: MagicMock,
) -> None:
    # Arrange
    ticket_repo.get_by_id.return_value = None

    # Act
    with pytest.raises(TicketNotFoundException) as error_info:
        parking_service.calculate_fee(404)

    # Assert
    assert "404" in str(error_info.value)


def test_calculate_fee_raises_when_ticket_already_paid(
    parking_service: ParkingService,
    ticket_repo: MagicMock,
    frozen_time: FrozenTimeProvider,
) -> None:
    # Arrange
    paid_ticket = Ticket(
        id=2,
        ticket_code="TCK-20261214-0002",
        license_plate="KR55555",
        spot_id=1,
        spot_type=SpotType.STANDARD,
        entry_time=frozen_time.now(),
        status=TicketStatus.PAID,
    )
    ticket_repo.get_by_id.return_value = paid_ticket

    # Act
    with pytest.raises(TicketAlreadyPaidException) as error_info:
        parking_service.calculate_fee(2)

    # Assert
    assert "TCK-20261214-0002" in str(error_info.value)


def test_register_exit_frees_spot_and_records_payment_when_fee_positive(
    parking_service: ParkingService,
    spot_repo: MagicMock,
    ticket_repo: MagicMock,
    payment_repo: MagicMock,
    frozen_time: FrozenTimeProvider,
) -> None:
    # Arrange
    entry_time = frozen_time.now()
    occupied_spot = Spot(
        id=3,
        spot_number="V-01",
        spot_type=SpotType.VIP,
        status=SpotStatus.OCCUPIED,
        floor=0,
        created_at=entry_time,
    )
    active_ticket = Ticket(
        id=10,
        ticket_code="TCK-20261214-0010",
        license_plate="WA11111",
        spot_id=3,
        spot_type=SpotType.VIP,
        entry_time=entry_time,
        status=TicketStatus.ACTIVE,
        spot=occupied_spot,
    )
    ticket_repo.get_by_id.return_value = active_ticket
    frozen_time.advance(timedelta(hours=2))

    # Act
    closed_ticket, payment = parking_service.register_exit(10, PaymentMethod.CARD)

    # Assert
    assert closed_ticket.status == TicketStatus.PAID
    assert closed_ticket.total_amount == 24.0
    assert closed_ticket.exit_time == frozen_time.now()
    assert payment is not None
    assert payment.amount == 24.0
    assert payment.payment_method == PaymentMethod.CARD
    spot_repo.set_status.assert_called_once_with(occupied_spot, SpotStatus.FREE)
    payment_repo.save.assert_called_once_with(payment)


def test_register_exit_within_grace_period_skips_payment_record(
    parking_service: ParkingService,
    spot_repo: MagicMock,
    ticket_repo: MagicMock,
    payment_repo: MagicMock,
    frozen_time: FrozenTimeProvider,
) -> None:
    # Arrange
    entry_time = frozen_time.now()
    occupied_spot = Spot(
        id=4,
        spot_number="S-02",
        spot_type=SpotType.STANDARD,
        status=SpotStatus.OCCUPIED,
        floor=0,
        created_at=entry_time,
    )
    active_ticket = Ticket(
        id=11,
        ticket_code="TCK-20261214-0011",
        license_plate="WA22222",
        spot_id=4,
        spot_type=SpotType.STANDARD,
        entry_time=entry_time,
        status=TicketStatus.ACTIVE,
        spot=occupied_spot,
    )
    ticket_repo.get_by_id.return_value = active_ticket
    frozen_time.advance(timedelta(minutes=10))

    # Act
    closed_ticket, payment = parking_service.register_exit(11, PaymentMethod.CASH)

    # Assert
    assert closed_ticket.status == TicketStatus.PAID
    assert closed_ticket.total_amount == 0.0
    assert payment is None
    spot_repo.set_status.assert_called_once_with(occupied_spot, SpotStatus.FREE)
    payment_repo.save.assert_not_called()
