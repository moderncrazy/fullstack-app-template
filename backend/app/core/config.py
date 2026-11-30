from dataclasses import dataclass
from os import getenv


@dataclass(frozen=True)
class Settings:
    database_url: str
    environment: str
    telemetry_enabled: bool
    trace_endpoint: str

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            database_url=getenv("DATABASE_URL", "postgresql://template:template@127.0.0.1:5432/template"),
            environment=getenv("APP_ENV", "development"),
            telemetry_enabled=getenv("TELEMETRY_ENABLED", "true").lower() == "true",
            trace_endpoint=getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "http://localhost:4318/v1/traces"),
        )
