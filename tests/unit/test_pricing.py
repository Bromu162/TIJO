from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.core.exceptions import InvalidParkingDurationException
from app.core.time_provider import FrozenTimeProvider
from app.models.enums import SpotType
from app.services.pricing.calculator import PricingCalculator
from app.services.pricing.strategies import (
    DisabledPricingStrategy,
    ElectricPricingStrategy,
    StandardPricingStrategy,
    VipPricingStrategy,
)

ENTRY_TIME = datetime(2026, 12, 14, 10, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def calculator(frozen_time: FrozenTimeProvider) -> PricingCalculator:
    return PricingCalculator(frozen_time)


def test_standard_strategy_charges_five_per_started_hour() -> None:
    # Arrange
    strategy = StandardPricingStrategy()

    # Act
    fee = strategy.calculate_fee(timedelta(hours=2))

    # Assert
    assert fee == Decimal("10.00")


def test_vip_strategy_charges_twelve_per_started_hour() -> None:
    # Arrange
    strategy = VipPricingStrategy()

    # Act
    fee = strategy.calculate_fee(timedelta(hours=2))

    # Assert
    assert fee == Decimal("24.00")


def test_electric_strategy_charges_eight_per_started_hour() -> None:
    # Arrange
    strategy = ElectricPricingStrategy()

    # Act
    fee = strategy.calculate_fee(timedelta(hours=3))

    # Assert
    assert fee == Decimal("24.00")


def test_disabled_strategy_charges_two_fifty_per_started_hour() -> None:
    # Arrange
    strategy = DisabledPricingStrategy()

    # Act
    fee = strategy.calculate_fee(timedelta(hours=3))

    # Assert
    assert fee == Decimal("7.50")


def test_strategy_returns_zero_for_zero_billable_duration() -> None:
    # Arrange
    strategy = StandardPricingStrategy()

    # Act
    fee = strategy.calculate_fee(timedelta(0))

    # Assert
    assert fee == Decimal("0.00")


def test_calculate_fee_returns_zero_within_grace_period(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME + timedelta(minutes=10)

    # Act
    breakdown = calculator.calculate(SpotType.STANDARD, ENTRY_TIME, exit_time)

    # Assert
    assert breakdown.grace_period_applied is True
    assert breakdown.charged_hours == 0
    assert breakdown.total_fee == Decimal("0.00")


def test_calculate_fee_returns_zero_at_exact_grace_period_boundary(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME + timedelta(minutes=15)

    # Act
    breakdown = calculator.calculate(SpotType.VIP, ENTRY_TIME, exit_time)

    # Assert
    assert breakdown.grace_period_applied is True
    assert breakdown.total_fee == Decimal("0.00")


def test_calculate_fee_charges_one_hour_for_sixteen_minute_stay(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME + timedelta(minutes=16)

    # Act
    breakdown = calculator.calculate(SpotType.STANDARD, ENTRY_TIME, exit_time)

    # Assert
    assert breakdown.grace_period_applied is False
    assert breakdown.charged_hours == 1
    assert breakdown.total_fee == Decimal("5.00")


def test_calculate_fee_charges_two_hours_for_sixty_one_minute_stay(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME + timedelta(minutes=61)

    # Act
    breakdown = calculator.calculate(SpotType.STANDARD, ENTRY_TIME, exit_time)

    # Assert
    assert breakdown.charged_hours == 2
    assert breakdown.total_fee == Decimal("10.00")


def test_calculate_fee_applies_daily_cap_for_long_single_day_stay(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME + timedelta(hours=10)

    # Act
    breakdown = calculator.calculate(SpotType.VIP, ENTRY_TIME, exit_time)

    # Assert
    assert breakdown.total_fee == Decimal("90.00")


def test_calculate_fee_applies_daily_cap_per_day_for_multi_day_stay(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME + timedelta(hours=30)

    # Act
    breakdown = calculator.calculate(SpotType.STANDARD, ENTRY_TIME, exit_time)

    # Assert
    assert breakdown.total_fee == Decimal("75.00")


def test_calculate_fee_uses_time_provider_when_exit_time_is_omitted(
    frozen_time: FrozenTimeProvider, calculator: PricingCalculator
) -> None:
    # Arrange
    entry_time = frozen_time.now()
    frozen_time.advance(timedelta(hours=2, minutes=30))

    # Act
    breakdown = calculator.calculate(SpotType.ELECTRIC, entry_time)

    # Assert
    assert breakdown.charged_hours == 3
    assert breakdown.total_fee == Decimal("24.00")


def test_calculate_fee_raises_error_when_exit_precedes_entry(
    calculator: PricingCalculator,
) -> None:
    # Arrange
    exit_time = ENTRY_TIME - timedelta(minutes=30)

    # Act
    with pytest.raises(InvalidParkingDurationException) as error_info:
        calculator.calculate(SpotType.STANDARD, ENTRY_TIME, exit_time)

    # Assert
    assert "earlier than entry time" in str(error_info.value)
