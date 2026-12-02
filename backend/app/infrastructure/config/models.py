from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StrictBool, StrictFloat, StrictInt, field_validator, model_validator


class ConfigModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class AppSettings(ConfigModel):
    name: str = Field(min_length=1)
    environment: Literal["development", "test", "production"]
    host: str = Field(min_length=1)
    port: StrictInt = Field(ge=1, le=65535)
    workers: Literal[1]


class DatabaseSettings(ConfigModel):
    url: SecretStr
    connect_timeout_seconds: StrictInt = Field(gt=0, le=120)
    pool_min_size: StrictInt = Field(ge=0)
    pool_max_size: StrictInt = Field(gt=0)
    pool_timeout_seconds: StrictInt = Field(gt=0, le=120)

    @model_validator(mode="after")
    def valid_pool_bounds(self) -> "DatabaseSettings":
        if self.pool_min_size > self.pool_max_size:
            raise ValueError("pool_min_size must not exceed pool_max_size")
        return self

    @field_validator("url")
    @classmethod
    def valid_connection(cls, value: SecretStr) -> SecretStr:
        parsed = urlsplit(value.get_secret_value())
        if parsed.scheme not in ("postgres", "postgresql") or not parsed.hostname or not parsed.path.strip("/"):
            raise ValueError("invalid PostgreSQL URL")
        return value


class SensitiveFields(ConfigModel):
    partial: tuple[str, ...]
    full: tuple[str, ...]

    @field_validator("partial", "full")
    @classmethod
    def valid_names(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if any(not name.strip().replace("_", "").replace("-", "") for name in value):
            raise ValueError("sensitive_fields must contain nonempty names")
        return value


LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class LoggingSettings(ConfigModel):
    level: LogLevel
    directory: str = Field(min_length=1)
    filename: str = Field(pattern=r"^[A-Za-z0-9_-]+\.log$")
    stdout_enabled: StrictBool
    file_enabled: StrictBool
    max_file_size_bytes: StrictInt = Field(ge=1024)
    retention_days: StrictInt = Field(ge=1)
    maintenance_interval_seconds: StrictInt = Field(ge=1)
    max_request_body_bytes: StrictInt = Field(ge=1, le=10_485_760)
    sensitive_fields: SensitiveFields

    @model_validator(mode="after")
    def validate_outputs(self) -> "LoggingSettings":
        if not self.stdout_enabled and not self.file_enabled:
            raise ValueError("at least one logging output is required")
        return self


class TraceSettings(ConfigModel):
    endpoint: str | None
    timeout_seconds: StrictFloat = Field(gt=0, le=120)
    sampling_rate: StrictFloat = Field(ge=0, le=1)

    @field_validator("endpoint")
    @classmethod
    def valid_endpoint(cls, value: str | None) -> str | None:
        if value is None:
            return value
        parsed = urlsplit(value)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("invalid OTLP URL")
        return value


class TelemetrySettings(ConfigModel):
    enabled: StrictBool
    service_name: str = Field(min_length=1)
    traces: TraceSettings

    @model_validator(mode="after")
    def require_endpoint(self) -> "TelemetrySettings":
        if self.enabled and not self.traces.endpoint:
            raise ValueError("traces endpoint is required when telemetry is enabled")
        return self


class DocumentationSettings(ConfigModel):
    enabled: StrictBool | None

    @field_validator("enabled", mode="before")
    @classmethod
    def parse_enabled(cls, value: object) -> object:
        if value == "true":
            return True
        if value == "false":
            return False
        return value


class ApiSettings(ConfigModel):
    documentation: DocumentationSettings

    def documentation_enabled(self, environment: str) -> bool:
        if self.documentation.enabled is not None:
            return self.documentation.enabled
        return environment in {"development", "test"}
