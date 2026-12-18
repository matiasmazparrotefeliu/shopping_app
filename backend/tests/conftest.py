import os
import tempfile
from pathlib import Path

_test_db_path = Path(tempfile.gettempdir()) / "shopping_app_shop101_test.db"
if _test_db_path.exists():
    _test_db_path.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db_path.as_posix()}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from src.infrastructure.db.base import Base  # noqa: E402
from src.infrastructure.db.session import engine  # noqa: E402


@pytest.fixture(autouse=True)
def database():
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
