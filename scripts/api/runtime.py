"""Compare the authority YAML with the actual HTTP OpenAPI endpoint."""
import json
import sys

from .differences import differences


def application(root):
    sys.path.insert(0, str(root / "backend"))
    from app.core.config import Settings
    from app.main import create_app
    settings = Settings.load(environ={
        "DATABASE_URL": "postgresql://127.0.0.1:1/no_database",
        "TELEMETRY_ENABLED": "false",
        "API_DOCUMENTATION_ENABLED": "true",
    })
    return create_app(settings)


def runtime_contract(app):
    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        result = client.get("/openapi.json")
    result.raise_for_status()
    return result.json()


def report_differences(expected, actual):
    for difference in differences(expected, actual):
        yield (
            f"API001: {difference.kind} {difference.path}\n"
            f"  expected: {json.dumps(difference.expected, ensure_ascii=False, sort_keys=True)}\n"
            f"  actual:   {json.dumps(difference.actual, ensure_ascii=False, sort_keys=True)}"
        )
