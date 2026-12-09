import os
import pathlib

DB = pathlib.Path(__file__).parent / "_test.db"
DB.unlink(missing_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{DB.as_posix()}"
os.environ["DB_HOSTADDR"] = ""

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def loaded_db():
    from app.core.db import get_engine
    from app.models import Base
    from scripts import load_db

    Base.metadata.create_all(get_engine())
    load_db.main()
    return True


@pytest.fixture(scope="session")
def client(loaded_db):
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
