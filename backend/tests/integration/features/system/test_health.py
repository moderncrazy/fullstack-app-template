import pytest
import json
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient

from app.main import create_app
from app.core.config import Settings


pytestmark = [pytest.mark.engineering, pytest.mark.eng_lifecycle]


def test_health_is_independent_of_database_and_ready_reports_failures(monkeypatch) -> None:
    settings = Settings.load(environ={"DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false"})
    with TestClient(create_app(settings)) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {
            "code": 0, "data": {"status": "healthy"}, "error": None, "message": "成功",
        }
        assert health.headers["x-request-id"]
        ready = client.get("/ready")
        assert ready.status_code == 503
        assert ready.json() == {
            "code": 100010, "data": None, "error": {"type": "SERVICE_UNAVAILABLE", "fields": None},
            "message": "数据库未就绪",
        }


def test_unexpected_failure_has_public_envelope_and_safe_service_log(monkeypatch, tmp_path, capsys) -> None:
    settings = Settings.load(environ={"DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false", "LOG_DIRECTORY": str(tmp_path / "logs")})
    app = create_app(settings)

    @app.get("/test-failure")
    def failing_route() -> None:
        raise RuntimeError("internal-password-example")

    with TestClient(app) as client:
        result = client.get("/test-failure?token=private-value")
    assert result.status_code == 500
    assert result.headers["x-request-id"]
    assert result.json() == {
        "code": 100009, "data": None, "error": {"type": "INTERNAL_ERROR", "fields": None}, "message": "服务内部错误",
    }
    output = (tmp_path / "logs/app.log").read_text()
    assert output == capsys.readouterr().out
    assert "internal-password-example" not in output
    assert "private-value" not in output
    records = [json.loads(line) for line in output.splitlines()]
    failures = [record for record in records if record["event"] == "unhandled_exception"]
    requests = [record for record in records if record["event"] == "http_request"]
    assert len(failures) == 1
    assert failures[0]["exception_type"] == "RuntimeError"
    assert failures[0]["level"] == "ERROR"
    assert failures[0]["stack"]
    assert len(requests) == 1
    assert requests[0]["params"]["token"] == ["***"]
    assert parse_qs(urlsplit(requests[0]["url"]).query)["token"] == ["***"]
    assert requests[0]["status_code"] == 500
    assert failures[0]["request_id"] == requests[0]["request_id"] == result.headers["x-request-id"]
