from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from fastapi import FastAPI

from app.infrastructure.config.models import TelemetrySettings
from app.infrastructure.trace_privacy import SafeSpanExporter


def configure_tracing(app: FastAPI, settings: TelemetrySettings, environment: str) -> TracerProvider | None:
    if not settings.enabled:
        return None
    provider = TracerProvider(shutdown_on_exit=False, sampler=ParentBased(TraceIdRatioBased(settings.traces.sampling_rate)), resource=Resource.create({
        "service.name": settings.service_name, "deployment.environment.name": environment,
    }))
    exporter = SafeSpanExporter(endpoint=settings.traces.endpoint, timeout=settings.traces.timeout_seconds)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider, exclude_spans=["send", "receive"],
                                      excluded_urls=r"/(?:health|ready)(?:\?|$)")
    PsycopgInstrumentor().instrument(tracer_provider=provider, capture_parameters=False)
    return provider
