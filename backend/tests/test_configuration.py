from pathlib import Path

import pytest

from app.core.config import APP_ROOT, ConfigurationError, Settings


TEST_ENV = {"DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false"}


def test_configuration_defaults_are_typed_and_frozen() -> None:
    settings = Settings.load(environ=TEST_ENV)
    assert settings.app.port == 8000
    assert settings.database.connect_timeout_seconds == 2
    assert settings.logging.retention_days == 7
    assert not settings.telemetry.enabled
    with pytest.raises(ValueError):
        settings.app.port = 9000


def test_environment_overrides_dotenv_and_yaml(tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("APP_PORT=8100\nLOG_RETENTION_DAYS=3\nDATABASE_URL=postgresql://localhost:5432/sample\n")
    settings = Settings.load(environ={**TEST_ENV, "APP_PORT": "8200"}, dotenv_path=dotenv)
    assert settings.app.port == 8200
    assert settings.logging.retention_days == 3
    assert settings.database.url.get_secret_value() == TEST_ENV["DATABASE_URL"]


@pytest.mark.parametrize("environment", [
    {},
    {**TEST_ENV, "APP_PORT": "invalid"},
    {**TEST_ENV, "APP_WORKERS": "2"},
    {**TEST_ENV, "TELEMETRY_ENABLED": "true"},
    {**TEST_ENV, "LOG_STDOUT_ENABLED": "false", "LOG_FILE_ENABLED": "false"},
    {**TEST_ENV, "DATABASE_URL": "not-a-url-sensitive-marker"},
    {**TEST_ENV, "DATABASE_URL": "postgresql://template:template@localhost:5432/test", "APP_ENV": "production"},
])
def test_invalid_or_missing_configuration_rejected_without_values(environment) -> None:
    with pytest.raises(ConfigurationError) as error:
        Settings.load(environ=environment)
    assert "not-a-url-sensitive-marker" not in str(error.value)
    assert "template:template" not in str(error.value)


def test_unknown_yaml_key_rejected(tmp_path) -> None:
    path = tmp_path / "application.yaml"
    path.write_text((APP_ROOT / "config/application.yaml").read_text()+"\nunknown: true\n")
    with pytest.raises(ConfigurationError, match="unknown"):
        Settings.load(config_file=path, environ=TEST_ENV)
