import pytest
import json

from fastapi.testclient import TestClient

from app.infrastructure.responses import RequestBody
from app.main import create_app
from app.core.config import Settings


pytestmark = [pytest.mark.engineering, pytest.mark.eng_logging]


class ExampleBody(RequestBody):
    name: str
    nested: dict
    tags: list


def test_request_logging_preserves_non_sensitive_values_and_rejects_unknown_fields(monkeypatch, tmp_path) -> None:
    fields = Settings.load(environ={}).logging.sensitive_fields.full
    settings = Settings.load(environ={
        "DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false",
        "CFG__LOGGING__SENSITIVE_FIELDS__FULL": json.dumps([*fields, "account_number"]), "LOG_DIRECTORY": str(tmp_path / "logs"),
    })
    app = create_app(settings)

    @app.get("/example")
    def get_example() -> dict:
        return {"name": "order"}

    @app.post("/example")
    def create_example(body: ExampleBody) -> dict:
        return body.model_dump()

    with TestClient(app) as client:
        client.get("/example?page=1&token=secret&page=2")
        payload = {"name": "order", "nested": {"token": "secret", "account_number": "private"}, "tags": ["a", "b"]}
        response = client.post("/example", json=payload)
        assert response.json() == payload
        assert client.post("/example", json={**payload, "extra": "forbidden"}).status_code == 422
        assert client.post("/example", content="{" * 70000, headers={"content-type": "application/json"}).status_code == 422
    records = [json.loads(line) for line in (tmp_path / "logs/app.log").read_text().splitlines()]
    requests = [item for item in records if item["event"] == "http_request"]
    assert requests[0]["params"] == {"page": ["1", "2"], "token": ["***"]}
    assert requests[1]["params"] == {
        "query": {},
        "body": {"name": "order", "nested": {"token": "***", "account_number": "***"}, "tags": ["a", "b"]},
    }
    assert requests[3]["params"] == {"query": {}, "body": {"_body": "[OMITTED: size limit]"}}
    assert "private" not in (tmp_path / "logs/app.log").read_text()


def test_patch_request_logs_query_and_body_without_changing_application_input(tmp_path) -> None:
    settings = Settings.load(environ={
        "DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false",
        "LOG_DIRECTORY": str(tmp_path / "logs"),
    })
    app = create_app(settings)

    @app.patch("/example")
    def update_example(body: ExampleBody) -> dict:
        return body.model_dump()

    payload = {"name": "order", "nested": {"phone": "12345678", "token": "private-value"}, "tags": ["a"]}
    with TestClient(app) as client:
        response = client.patch("/example?phone=1234567&token=private-value", json=payload)
        assert response.status_code == 200
        assert response.json() == payload
    records = [json.loads(line) for line in (tmp_path / "logs/app.log").read_text().splitlines()]
    requests = [item for item in records if item["event"] == "http_request"]
    assert len(requests) == 1
    assert requests[0]["method"] == "PATCH"
    assert requests[0]["params"] == {
        "query": {"phone": ["123***567"], "token": ["***"]},
        "body": {"name": "order", "nested": {"phone": "123***678", "token": "***"}, "tags": ["a"]},
    }
    assert "private-value" not in requests[0]["url"]
    assert "private-value" not in (tmp_path / "logs/app.log").read_text()
