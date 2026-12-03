"""Restrict automatic telemetry attributes before the external OTLP boundary."""
from collections.abc import Sequence

from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import Event, ReadableSpan
from opentelemetry.sdk.trace.export import SpanExportResult
from opentelemetry.trace import Link, SpanKind, Status
from opentelemetry.util.types import Attributes

# Keep stable operational metadata, not raw URLs, headers, query/body, or SQL.
SAFE_ATTRIBUTES = frozenset({
    "http.method", "http.request.method", "http.route", "http.status_code",
    "http.response.status_code", "http.scheme", "url.scheme",
    "http.flavor", "network.protocol.version", "db.system", "db.system.name",
    "db.operation", "db.operation.name", "error.type", "exception.type",
})


def safe_attributes(attributes: Attributes) -> Attributes:
    return {key: value for key, value in (attributes or {}).items() if key in SAFE_ATTRIBUTES}


def safe_name(span: ReadableSpan) -> str:
    attributes = span.attributes or {}
    if span.kind == SpanKind.SERVER:
        method = attributes.get("http.request.method", attributes.get("http.method", "HTTP"))
        route = attributes.get("http.route", "/[unmatched]")
        return f"{method} {route}"
    if "db.system" in attributes or "db.system.name" in attributes:
        operation = attributes.get("db.operation.name", attributes.get("db.operation", "database"))
        return str(operation)
    # Manually named application spans must use stable names, never input values.
    return span.name.split("?", 1)[0]


def safe_events(span: ReadableSpan) -> list[Event]:
    events = []
    for event in span.events:
        if event.name == "exception":
            events.append(Event("exception", safe_attributes(event.attributes), event.timestamp))
    return events


def sanitize_span(span: ReadableSpan) -> ReadableSpan:
    # The SDK exposes finished spans as read-only. Construct an export-only view;
    # do not mutate the original span or change its trace context.
    return ReadableSpan(
        name=safe_name(span),
        context=span.context,
        parent=span.parent,
        resource=span.resource,
        attributes=safe_attributes(span.attributes),
        events=safe_events(span),
        links=[Link(link.context) for link in span.links],
        kind=span.kind,
        status=Status(span.status.status_code),
        start_time=span.start_time,
        end_time=span.end_time,
        instrumentation_scope=span.instrumentation_scope,
    )


class SafeSpanExporter(OTLPSpanExporter):
    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        return super().export([sanitize_span(span) for span in spans])
