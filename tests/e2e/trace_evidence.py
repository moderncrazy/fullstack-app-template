import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
    ExportTraceServiceResponse,
)

TRACES: dict[str, list[dict[str, str | bool]]] = {}
SENSITIVE_MARKER = b"trace-private-fixture-value"


class EvidenceReceiver(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        payload = ExportTraceServiceRequest.FromString(self.rfile.read(int(self.headers["Content-Length"])))
        for resource in payload.resource_spans:
            names = [item.value.string_value for item in resource.resource.attributes if item.key == "service.name"]
            service = next(iter(names), "")
            for scope in resource.scope_spans:
                for span in scope.spans:
                    TRACES.setdefault(span.trace_id.hex(), []).append({
                        "service": service, "name": span.name, "id": span.span_id.hex(),
                        "parent": span.parent_span_id.hex(), "scope": scope.scope.name,
                        # Only retain a boolean about the synthetic test value, never raw attributes.
                        "sensitive_marker_present": SENSITIVE_MARKER in span.SerializeToString(),
                    })
        self.send_response(200)
        self.send_header("Content-Type", "application/x-protobuf")
        self.end_headers()
        self.wfile.write(ExportTraceServiceResponse().SerializeToString())

    def do_GET(self) -> None:
        trace: object = TRACES.get(self.path.removeprefix("/traces/"), [])
        if self.path == "/span-count":
            trace = {"count": sum(len(spans) for spans in TRACES.values())}
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(trace).encode())


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 4319), EvidenceReceiver).serve_forever()
