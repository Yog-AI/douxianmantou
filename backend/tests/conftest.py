from collections.abc import Generator
from importlib import import_module
import os

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import get_engine

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
get_settings.cache_clear()
get_engine.cache_clear()

app = import_module("app.main").app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client
