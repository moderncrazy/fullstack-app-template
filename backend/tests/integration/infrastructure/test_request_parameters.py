import json

from fastapi.testclient import TestClient

from app.infrastructure.responses import RequestBody
from app.main import create_app
from app.core.config import Settings


class ExampleBody(RequestBody):
    name: str
    nested: dict
    tags: list


def test_request_logging_preserves_non_sensitive_values_and_rejects_unknown_fields(monkeypatch, tmp_path) -> None:
    fields = Settings.load(environ={}).logging.sensitive_fields
    settings = Settings.load(environ={
        "DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false",
        "CFG__LOGGING__SENSITIVE_FIELDS": json.dumps([*fields, "account_number"]), "LOG_DIRECTORY": str(tmp_path / "logs"),
    })
    app = create_app(settings)

    @app.post("/example")
    def create_example(body: ExampleBody) -> dict:
        return body.model_dump()

    with TestClient(app) as client:
        client.get("/health?page=1&token=secret&page=2")
        payload = {"name": "order", "nested": {"token": "secret", "account_number": "private"}, "tags": ["a", "b"]}
        response = client.post("/example", json=payload)
        assert response.json() == payload
        assert client.post("/example", json={**payload, "extra": "forbidden"}).status_code == 422
        assert client.post("/example", content="{" * 70000, headers={"content-type": "application/json"}).status_code == 422
    records = [json.loads(line) for line in (tmp_path / "logs/app.log").read_text().splitlines()]
    requests = [item for item in records if item["event"] == "http_request"]
    assert requests[0]["params"] == {"page": ["1", "2"], "token": ["[REDACTED]"]}
    assert requests[1]["params"] == {
        "name": "order", "nested": {"token": "[REDACTED]", "account_number": "[REDACTED]"}, "tags": ["a", "b"],
    }
    assert requests[3]["params"] == {"_body": "[OMITTED: size limit]"}
    assert "private" not in (tmp_path / "logs/app.log").read_text()
