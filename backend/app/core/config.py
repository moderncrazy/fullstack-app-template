import json
import os
import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from pydantic import ValidationError, model_validator

from app.core.config_models import AppSettings, ConfigModel, DatabaseSettings, LoggingSettings, TelemetrySettings

APP_ROOT = Path(__file__).resolve().parents[2]
ENV_FIELDS = {
    "APP_NAME": ("app.name", "string"),
    "APP_ENV": ("app.environment", "string"),
    "APP_HOST": ("app.host", "string"),
    "APP_PORT": ("app.port", "json"),
    "APP_WORKERS": ("app.workers", "json"),
    "DATABASE_URL": ("database.url", "string"),
    "DATABASE_CONNECT_TIMEOUT_SECONDS": ("database.connect_timeout_seconds", "json"),
    "LOG_LEVEL": ("logging.level", "string"),
    "LOG_DIRECTORY": ("logging.directory", "string"),
    "LOG_FILENAME": ("logging.filename", "string"),
    "LOG_STDOUT_ENABLED": ("logging.stdout_enabled", "json"),
    "LOG_FILE_ENABLED": ("logging.file_enabled", "json"),
    "LOG_MAX_FILE_SIZE_BYTES": ("logging.max_file_size_bytes", "json"),
    "LOG_RETENTION_DAYS": ("logging.retention_days", "json"),
    "LOG_MAINTENANCE_INTERVAL_SECONDS": ("logging.maintenance_interval_seconds", "json"),
    "LOG_MAX_REQUEST_BODY_BYTES": ("logging.max_request_body_bytes", "json"),
    "LOG_SENSITIVE_FIELDS": ("logging.sensitive_fields", "extend"),
    "TELEMETRY_ENABLED": ("telemetry.enabled", "json"),
    "OTEL_SERVICE_NAME": ("telemetry.service_name", "string"),
    "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": ("telemetry.traces.endpoint", "string"),
    "OTEL_EXPORTER_OTLP_TIMEOUT_SECONDS": ("telemetry.traces.timeout_seconds", "json"),
    "OTEL_TRACE_SAMPLING_RATE": ("telemetry.traces.sampling_rate", "json"),
}
PLACEHOLDER = re.compile(r"^\$\{([A-Z][A-Z0-9_]*)\}$")


class ConfigurationError(ValueError):
    """Configuration is invalid; never include configuration values."""


def read_dotenv(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    result: dict[str, str] = {}
    try:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, separator, value = line.partition("=")
            if not separator or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", key.strip()):
                raise ConfigurationError(f"invalid .env assignment at line {number}")
            value = value.strip()
            if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
                value = value[1:-1]
            result[key.strip()] = value
    except OSError:
        raise ConfigurationError("cannot read .env") from None
    return result


def read_yaml(path: Path) -> dict:
    try:
        result = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError, UnicodeError):
        raise ConfigurationError("cannot read application YAML") from None
    if not isinstance(result, dict):
        raise ConfigurationError("application YAML must be a mapping")
    return result


def apply_environment(data: dict, environment: Mapping[str, str]) -> None:
    for name, (path, kind) in ENV_FIELDS.items():
        keys = path.split(".")
        target = data
        for key in keys[:-1]:
            if not isinstance(target.get(key), dict):
                raise ConfigurationError(f"missing configuration section: {path}")
            target = target[key]
        key = keys[-1]
        current = target.get(key)
        if name not in environment:
            if isinstance(current, str) and PLACEHOLDER.fullmatch(current):
                target[key] = None
            continue
        raw = environment[name]
        try:
            if kind == "json":
                target[key] = json.loads(raw)
            elif kind == "extend":
                if not isinstance(current, list):
                    raise ConfigurationError(f"invalid configuration field: {path}")
                target[key] = current + [item.strip() for item in raw.split(",") if item.strip()]
            else:
                target[key] = raw
        except (ValueError, TypeError):
            raise ConfigurationError(f"invalid configuration field: {path}") from None


class Settings(ConfigModel):
    app: AppSettings
    database: DatabaseSettings
    logging: LoggingSettings
    telemetry: TelemetrySettings

    @model_validator(mode="after")
    def no_example_credentials(self) -> "Settings":
        if self.app.environment == "production":
            parsed = urlsplit(self.database.url.get_secret_value())
            if parsed.username == "template" and parsed.password == "template":
                raise ValueError("example database credentials forbidden in production")
        return self

    @classmethod
    def load(
        cls, config_file: Path | None = None, environ: Mapping[str, str] | None = None,
        dotenv_path: Path | None = None,
    ) -> "Settings":
        if environ is None:
            environ = os.environ
            if dotenv_path is None:
                dotenv_path = APP_ROOT / ".env"
        environment = {}
        if dotenv_path is not None:
            environment.update(read_dotenv(dotenv_path))
        environment.update(environ)
        if config_file is None:
            config_file = Path(environment.get("CONFIG_FILE", str(APP_ROOT / "config/application.yaml")))
        if not config_file.is_absolute():
            config_file = APP_ROOT / config_file
        data = read_yaml(config_file)
        apply_environment(data, environment)
        try:
            return cls.model_validate(data)
        except ValidationError as exc:
            fields = []
            for issue in exc.errors(include_input=False):
                fields.append(".".join(str(part) for part in issue["loc"]))
            raise ConfigurationError("invalid configuration: " + ", ".join(fields)) from None
