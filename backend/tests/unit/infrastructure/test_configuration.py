from pathlib import Path

import pytest

from app.core.config import APP_ROOT, ConfigurationError, Settings
from app.core.config_declarations import render_example, validation_environment


TEST_ENV = {"DATABASE_URL": "postgresql://127.0.0.1:1/no_database", "TELEMETRY_ENABLED": "false"}


pytestmark = [pytest.mark.engineering, pytest.mark.eng_configuration]


def test_configuration_defaults_are_typed_and_frozen() -> None:
    settings = Settings.load(environ={})
    assert settings.app.port == 8000
    assert settings.database.connect_timeout_seconds == 2
    assert settings.logging.retention_days == 7
    assert settings.telemetry.enabled
    with pytest.raises(ValueError):
        settings.app.port = 9000


def test_environment_overrides_dotenv_and_yaml(tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("APP_PORT=8100\nCFG__LOGGING__RETENTION_DAYS=3\nDATABASE_URL=postgresql://localhost:5432/sample\n")
    settings = Settings.load(environ={**TEST_ENV, "APP_PORT": "8200", "UNRELATED": "ignored"}, dotenv_path=dotenv)
    assert settings.app.port == 8200
    assert settings.logging.retention_days == 3
    assert settings.database.url.get_secret_value() == TEST_ENV["DATABASE_URL"]


def test_temporary_override_precedence_and_legacy_system_variable(tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("CFG__APP__PORT=8100\n")
    settings = Settings.load(environ={"APP_PORT": "8200", "CFG__APP__PORT": "8300", "LOG_RETENTION_DAYS": "30"}, dotenv_path=dotenv)
    assert settings.app.port == 8300
    assert settings.logging.retention_days == 7
    assert Settings.load(environ={"APP_PORT": "8200"}, dotenv_path=dotenv).app.port == 8200


@pytest.mark.parametrize("environment", [
    {"APP_PORT": "invalid"},
    {"CFG__APP__WORKERS": "2"},
    {"TELEMETRY_ENABLED": "true", "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": ""},
    {"CFG__LOGGING__STDOUT_ENABLED": "false", "CFG__LOGGING__FILE_ENABLED": "false"},
    {"DATABASE_URL": "not-a-url-sensitive-marker"},
    {"APP_ENV": "production"},
    {"DATABASE_URL": ""},
    {"CFG__LOGGING__MISSING": "1"},
])
def test_invalid_configuration_rejected_without_values(environment) -> None:
    with pytest.raises(ConfigurationError) as error:
        Settings.load(environ=environment)
    assert "not-a-url-sensitive-marker" not in str(error.value)
    assert "template:template" not in str(error.value)


def test_unknown_yaml_key_rejected(tmp_path) -> None:
    path = tmp_path / "application.yaml"
    path.write_text((APP_ROOT / "config/application.yaml").read_text()+"\nunknown: true\n")
    with pytest.raises(ConfigurationError, match="unknown"):
        Settings.load(config_file=path, environ=TEST_ENV)


def test_unknown_local_variable_is_rejected(tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("LOG_RETENTION_DAYS=30\n")
    with pytest.raises(ConfigurationError, match="unknown local configuration variable"):
        Settings.load(environ={}, dotenv_path=dotenv)


def test_required_placeholder_uses_dotenv_without_system_variable(tmp_path) -> None:
    path = tmp_path / "application.yaml"
    source = (APP_ROOT / "config/application.yaml").read_text()
    path.write_text(source.replace('${DATABASE_URL:"postgresql://template:template@127.0.0.1:5432/template"}', '${DATABASE_URL}'))
    dotenv = tmp_path / ".env"
    dotenv.write_text("DATABASE_URL=postgresql://localhost:5432/sample\n")
    assert Settings.load(config_file=path, environ={}, dotenv_path=dotenv).database.url.get_secret_value().endswith("/sample")
    assert Settings.load(config_file=path, environ=TEST_ENV, dotenv_path=dotenv).database.url.get_secret_value().endswith("/no_database")
    with pytest.raises(ConfigurationError, match="missing configuration variable"):
        Settings.load(config_file=path, environ={})
    with pytest.raises(ConfigurationError, match="invalid configuration field"):
        Settings.load(config_file=path, environ={"DATABASE_URL": ""}, dotenv_path=dotenv)


def test_generated_examples_only_list_declarations() -> None:
    data = {"fixed": 7, "text": '${TEXT:"postgresql://localhost:5432/db"}', "required": "${REQUIRED}", "rate": "${RATE:1.0}"}
    assert render_example(data).splitlines()[1:] == ["TEXT=postgresql://localhost:5432/db", "REQUIRED=", "RATE=1.0"]
    with pytest.raises(ConfigurationError):
        render_example({"value": "${VALUE:bad}"})
    with pytest.raises(ConfigurationError):
        render_example({"one": "${SAME:1}", "two": "${SAME:2}"})

def test_dotenv_duplicate_and_quoted_values(tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text('LOG_DIRECTORY="./path with space"\n')
    assert Settings.load(environ={}, dotenv_path=dotenv).logging.directory == "./path with space"
    dotenv.write_text("APP_PORT=8100\nAPP_PORT=8200\n")
    with pytest.raises(ConfigurationError, match="duplicate .env assignment"):
        Settings.load(environ={}, dotenv_path=dotenv)


def test_duplicate_yaml_key_rejected(tmp_path) -> None:
    path = tmp_path / "application.yaml"
    source = (APP_ROOT / "config/application.yaml").read_text()
    path.write_text(source.replace("  workers: 1", "  workers: 1\n  workers: 1"))
    with pytest.raises(ConfigurationError, match="duplicate YAML"):
        Settings.load(config_file=path, environ={})


def test_validation_fixtures_are_only_for_required_declarations() -> None:
    data = {"required": "${REQUIRED}", "optional": "${OPTIONAL:1}", "fixed": 7}
    assert validation_environment(data, {"REQUIRED": "test-value"}) == {"REQUIRED": "test-value"}
    with pytest.raises(ConfigurationError):
        validation_environment(data, {})
    with pytest.raises(ConfigurationError):
        validation_environment(data, {"REQUIRED": "test-value", "OPTIONAL": "2"})
    with pytest.raises(ConfigurationError):
        validation_environment(data, {"REQUIRED": ""})


@pytest.mark.parametrize("name", ["POSTGRES_16_URL", "POSTGRES_18_VECTOR_URL", "POSTGRES_18_GIS_URL"])
def test_versioned_database_url(name, tmp_path) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("DATABASE_URL=postgresql://localhost:5432/local\n")
    url = TEST_ENV["DATABASE_URL"]
    assert Settings.load(environ={name: url}, dotenv_path=dotenv).database.url.get_secret_value() == url
    with pytest.raises(ConfigurationError):
        Settings.load(environ={name: ""}, dotenv_path=dotenv)


def test_ambiguous_database_requires_explicit_selection() -> None:
    env = {"POSTGRES_15_URL": "marker", "POSTGRES_16_URL": "other"}
    with pytest.raises(ConfigurationError, match="multiple PostgreSQL") as exc:
        Settings.load(environ=env)
    assert "marker" not in str(exc.value)
    assert Settings.load(environ={**env, **TEST_ENV}).database.url.get_secret_value() == TEST_ENV["DATABASE_URL"]
