"""Shared fixtures for API integration tests against PostgreSQL with pgRouting."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.main import app
from app.models import Edge, Node, RouteHistory  # noqa: F401
from app.db import session as db_session
from app.routes import network as network_routes


@pytest.fixture(scope="session")
def test_engine():
    """Create a separate test database engine and fail clearly when not configured."""
    url = os.getenv(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://postgres:admin123@localhost:5432/routing_test_db",
    )
    engine = create_engine(url, pool_pre_ping=True)
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pgrouting"))
    yield engine
    engine.dispose()


@pytest.fixture
def client(test_engine, monkeypatch):
    """Isolate every API test using empty tables in the configured test database."""
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    factory = sessionmaker(test_engine, expire_on_commit=False)
    monkeypatch.setattr(db_session, "SessionLocal", factory)
    monkeypatch.setattr(network_routes, "SessionLocal", factory)
    monkeypatch.setattr(network_routes, "engine", test_engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(test_engine)
