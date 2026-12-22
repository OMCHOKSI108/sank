import json
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import reset_rate_limits
from app.db.base import Base
from app.db.session import get_db
from app.main import app

TEST_PAYLOADS = json.loads((Path(__file__).parent / "fixtures/test_payloads.json").read_text())


@pytest.fixture(autouse=True)
def _clear_rate_limits() -> Generator[None, None, None]:
    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest.fixture
def payloads() -> dict[str, dict[str, object]]:
    return TEST_PAYLOADS


@pytest.fixture
def db() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(db: Session) -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
