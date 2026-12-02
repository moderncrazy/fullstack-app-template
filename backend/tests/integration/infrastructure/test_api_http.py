"""HTTP integration of the shared API error envelope and validation."""
import pytest
from typing import Annotated

from fastapi import Query
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.infrastructure.schemas.requests import RequestQuery
from app.infrastructure.errors.definitions import VALIDATION_ERROR, INTERNAL_ERROR, SERVICE_UNAVAILABLE
from app.infrastructure.errors.exceptions import BusinessError


pytestmark = [pytest.mark.engineering, pytest.mark.eng_api]


class ExampleQuery(RequestQuery):
    count: int


def test_public_errors_and_real_http(tmp_path):
    app = create_app(Settings.load(environ={"TELEMETRY_ENABLED": "false", "LOG_DIRECTORY": str(tmp_path),
                                                "DATABASE_URL": "postgresql://127.0.0.1:1/no_database"}))

    @app.get("/example")
    def example(request: Annotated[ExampleQuery, Query()]):
        return {"count": request.count}

    @app.get("/failure")
    def failure():
        raise BusinessError(SERVICE_UNAVAILABLE)

    with TestClient(app) as client:
        assert client.get("/example?count=1").json() == {"count": 1}
        response = client.get("/example?count=1&extra=2")
        assert response.status_code == 422
        assert response.json()["code"] == VALIDATION_ERROR.code == 100001
        response = client.get("/failure")
        assert response.status_code == 503
        assert response.json() == {"code": 100010, "data": None,
                                   "error": {"type": "SERVICE_UNAVAILABLE", "fields": None},
                                   "message": SERVICE_UNAVAILABLE.message}
        assert response.headers["x-request-id"]
    assert INTERNAL_ERROR.code == 100009
