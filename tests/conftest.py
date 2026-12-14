from collections.abc import Generator
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_time_provider
from app.core.time_provider import FrozenTimeProvider
from app.main import app
from app.models.seed import seed_initial_spots

REFERENCE_TIME = datetime(2026, 12, 14, 10, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def frozen_time() -> FrozenTimeProvider:
    """Controllable clock fixed at a deterministic UTC moment."""
    return FrozenTimeProvider(REFERENCE_TIME)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Isolated in-memory SQLite session seeded with the default parking spots."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = testing_session_factory()
    seed_initial_spots(session)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(
    db_session: Session, frozen_time: FrozenTimeProvider
) -> Generator[TestClient, None, None]:
    """HTTP test client wired to the isolated database and the frozen clock."""
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_time_provider] = lambda: frozen_time
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
