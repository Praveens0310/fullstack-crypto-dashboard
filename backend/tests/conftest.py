"""Shared fixtures: the service is always backed by the real 29 Nov 2026
snapshot, so tests are deterministic and never touch the network."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app, get_market_service
from app.repositories import SnapshotFileRepository
from app.services import MarketService

SNAPSHOT = "tests/fixtures/snapshot.json"


@pytest.fixture()
def snapshot_repo():
    return SnapshotFileRepository(SNAPSHOT)


@pytest.fixture()
def service(snapshot_repo):
    return MarketService(snapshot_repo, cache_ttl_seconds=300)


@pytest.fixture()
def client(service):
    app.dependency_overrides[get_market_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def settings():
    Settings.reset()
    return Settings()
