from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from fastapi import FastAPI

from app.core.config import Settings


def configure_tracing(app: FastAPI, settings: Settings) -> TracerProvider | None:
    if not settings.telemetry_enabled:
        return None
    provider = TracerProvider(resource=Resource.create({
        "service.name": "backend", "deployment.environment.name": settings.environment,
    }))
    exporter = OTLPSpanExporter(endpoint=settings.trace_endpoint, timeout=2)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider, exclude_spans=["send", "receive"])
    PsycopgInstrumentor().instrument(tracer_provider=provider, capture_parameters=False)
    return provider
