import json
import os
import re
from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from pydantic import ValidationError, model_validator

from app.core.config_declarations import ConfigurationError, resolve
from app.core.config_models import AppSettings, ConfigModel, DatabaseSettings, LoggingSettings, TelemetrySettings

APP_ROOT = Path(__file__).resolve().parents[2]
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
    except (OSError, UnicodeError):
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
        local = {}
        if dotenv_path is not None:
            local = read_dotenv(dotenv_path)
        environment = {**local, **environ}
        if config_file is None:
            config_file = Path(environment.get("CONFIG_FILE", str(APP_ROOT / "config/application.yaml")))
        if not config_file.is_absolute():
            config_file = APP_ROOT / config_file
        data = read_yaml(config_file)
        resolve(data, local, environ)
        try:
            return cls.model_validate(data)
        except ValidationError as exc:
            fields = []
            for issue in exc.errors(include_input=False):
                fields.append(".".join(str(part) for part in issue["loc"]))
            raise ConfigurationError("invalid configuration: " + ", ".join(fields)) from None
