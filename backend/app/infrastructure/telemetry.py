from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from fastapi import FastAPI

from app.core.config import Settings


def configure_tracing(app: FastAPI, settings: Settings) -> TracerProvider | None:
    if not settings.telemetry.enabled:
        return None
    provider = TracerProvider(sampler=ParentBased(TraceIdRatioBased(settings.telemetry.traces.sampling_rate)), resource=Resource.create({
        "service.name": settings.telemetry.service_name, "deployment.environment.name": settings.app.environment,
    }))
    exporter = OTLPSpanExporter(endpoint=settings.telemetry.traces.endpoint, timeout=settings.telemetry.traces.timeout_seconds)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider, exclude_spans=["send", "receive"])
    PsycopgInstrumentor().instrument(tracer_provider=provider, capture_parameters=False)
    return provider
