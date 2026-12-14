from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from api.dependencies import Dependencies
from api.main import app


@pytest.fixture
def database(monkeypatch):
    database = MagicMock()
    monkeypatch.setattr(Dependencies, "meta_conn", database)
    return database


def test_readiness_when_database_available(database):
    connection = database.connect.return_value.__enter__.return_value
    connection.execute.return_value.scalar_one.return_value = 1

    response = TestClient(app).get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert str(connection.execute.call_args.args[0]) == "SELECT 1"
    database.connect.return_value.__exit__.assert_called_once()


@pytest.mark.parametrize("failure_stage", ["connect", "execute"])
def test_readiness_when_database_unavailable(database, failure_stage):
    error = OperationalError("SELECT 1", {}, Exception("private database details"))
    if failure_stage == "connect":
        database.connect.side_effect = error
    else:
        connection = database.connect.return_value.__enter__.return_value
        connection.execute.side_effect = error

    response = TestClient(app).get("/readyz")

    assert response.status_code == 503
    assert response.json() == {"status": "not ready"}
    assert "private database details" not in response.text
    if failure_stage == "execute":
        database.connect.return_value.__exit__.assert_called_once()


def test_readiness_recovers(database):
    database.connect.side_effect = RuntimeError("database unavailable")
    client = TestClient(app)
    assert client.get("/readyz").status_code == 503

    database.connect.side_effect = None
    assert client.get("/readyz").status_code == 200
