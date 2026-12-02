from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app


pytestmark = [pytest.mark.engineering, pytest.mark.eng_api]


@pytest.mark.parametrize("environment,enabled,expected", [
    ("development", None, True),
    ("test", None, True),
    ("production", None, False),
    ("production", "true", True),
    ("development", "false", False),
])
def test_documentation_access(environment, enabled, expected, tmp_path):
    variables = {
        "APP_ENV": environment, "TELEMETRY_ENABLED": "false",
        "DATABASE_URL": "postgresql://fixture:fixture@127.0.0.1:1/no_database",
        "LOG_DIRECTORY": str(tmp_path),
    }
    if enabled is not None:
        variables["API_DOCUMENTATION_ENABLED"] = enabled
    app = create_app(Settings.load(environ=variables))
    status = 404
    if expected:
        status = 200
    with TestClient(app) as client:
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert client.get(path).status_code == status
        assert client.get("/health").status_code == 200
    assert "/health" in app.openapi()["paths"]


def test_documentation_configuration_invalid():
    with pytest.raises(ValueError):
        Settings.load(environ={"API_DOCUMENTATION_ENABLED": "maybe"})
