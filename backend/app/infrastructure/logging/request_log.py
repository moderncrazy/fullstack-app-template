import asyncio
import json
import logging
import os
import sys
import traceback
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from time import monotonic
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import Request
from opentelemetry import trace
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.infrastructure.config.models import LoggingSettings, LogLevel
from app.infrastructure.logging.parameters import BodyCapture, query_fields, redact_fields, request_parameters
from app.infrastructure.responses import error_response
from app.infrastructure.errors.definitions import INTERNAL_ERROR

class JsonLines:
    def __init__(self, service: str, environment: str, settings: LoggingSettings) -> None:
        self.service = service
        self.environment = environment
        self.settings = settings
        self.path = Path(settings.directory) / settings.filename
        self.lock = Lock()

    def write(self, event: str, message: str, *, level: LogLevel | None = None, **fields: object) -> None:
        if level is None:
            level = "INFO"
            if event == "unhandled_exception":
                level = "ERROR"
        self.emit(event, message, level, redact_fields(fields, self.settings))

    def write_request(self, url: str, params: object, **fields: object) -> None:
        # URL and parameters have already been masked once by the request boundary.
        safe = redact_fields(fields, self.settings)
        self.emit("http_request", "Request completed", "INFO", {**safe, "url": url, "params": params})

    def emit(self, event: str, message: str, level: LogLevel, fields: dict[str, object]) -> None:
        now = datetime.now(UTC)
        if logging.getLevelNamesMapping()[level] < logging.getLevelNamesMapping()[self.settings.level]:
            return
        data = {
            "timestamp": now.isoformat(), "level": level, "service": self.service,
            "environment": self.environment, "event": event, "message": message, **fields,
        }
        line = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        with self.lock:
            if self.settings.stdout_enabled:
                print(line, end="", flush=True)
            if self.settings.file_enabled:
                try:
                    self.append(line.encode(), now)
                except OSError:
                    self.report_failure(now)

    def report_failure(self, now: datetime) -> None:
        print(json.dumps({
            "timestamp": now.isoformat(), "level": "ERROR", "service": self.service,
            "environment": self.environment, "event": "log_file_error",
            "message": "Unable to maintain app.log",
        }), file=sys.stdout, flush=True)

    def rotate(self, now: datetime, incoming: int = 0) -> None:
        if not self.path.exists():
            return
        stat = self.path.stat()
        previous = datetime.fromtimestamp(stat.st_mtime, UTC)
        if not stat.st_size:
            return
        if previous.date() == now.date() and stat.st_size + incoming <= self.settings.max_file_size_bytes:
            return
        archive = self.path.with_name(f"{self.path.stem}-{previous:%Y%m%dT%H%M%S%f}-{uuid4().hex}.zip")
        pending = archive.with_suffix(".tmp")
        try:
            with ZipFile(pending, "w", ZIP_DEFLATED, strict_timestamps=False) as zipped:
                zipped.write(self.path, self.path.name)
            os.utime(pending, (stat.st_mtime, stat.st_mtime))
            pending.replace(archive)
            self.path.unlink()
        finally:
            pending.unlink(missing_ok=True)

    def prune(self, now: datetime) -> None:
        for archive in self.path.parent.glob(f"{self.path.stem}-*.zip"):
            if datetime.fromtimestamp(archive.stat().st_mtime, UTC) <= now - timedelta(days=self.settings.retention_days):
                archive.unlink(missing_ok=True)

    def append(self, line: bytes, now: datetime) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.rotate(now, len(line))
        self.prune(now)
        with self.path.open("ab") as output:
            output.write(line)

    def maintain(self) -> None:
        if not self.settings.file_enabled:
            return
        with self.lock:
            now = datetime.now(UTC)
            try:
                self.rotate(now)
                self.prune(now)
            except OSError:
                self.report_failure(now)

    async def maintenance_loop(self) -> None:
        while True:
            await asyncio.to_thread(self.maintain)
            await asyncio.sleep(self.settings.maintenance_interval_seconds)


class RequestLogging:
    def __init__(self, app: ASGIApp, logger: JsonLines) -> None:
        self.app = app
        self.logger = logger
        self.probe_states: dict[str, bool] = {}
        self.probe_lock = Lock()

    def record_probe(self, path: str, status: int) -> None:
        available = status == 200
        with self.probe_lock:
            previous = self.probe_states.get(path, True)
            self.probe_states[path] = available
        if previous == available:
            return
        if available:
            self.logger.write("probe_recovered", "Probe recovered", path=path, status_code=status)
        else:
            self.logger.write("probe_failed", "Probe unavailable", level="WARNING", path=path, status_code=status)

    async def log_completion(self, request: Request, route: str, capture: BodyCapture,
                             capture_json: bool, status: int, fields: dict[str, object]) -> None:
        if request.method == "GET" and route in ("/health", "/ready"):
            await asyncio.to_thread(self.record_probe, route, status)
            return
        query, query_params = query_fields(request.query_params.multi_items(), self.logger.settings)
        url = route
        if query:
            url = f"{route}?{query}"
        body: object = {"_body": "[OMITTED: non-JSON content]"}
        if capture_json:
            body = capture.parameters()
        params = request_parameters(request.method, query_params, body)
        await asyncio.to_thread(self.logger.write_request, url, params, **fields)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        capture = BodyCapture(self.logger.settings)
        capture_json = (
            request.method in ("POST", "PUT", "PATCH")
            and request.headers.get("content-type", "").split(";", 1)[0].strip().lower() == "application/json"
        )
        request_id = uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        start = monotonic()
        span = trace.get_current_span().get_span_context()
        trace_id: str | None = None
        span_id: str | None = None
        if span.is_valid:
            trace_id = f"{span.trace_id:032x}"
            span_id = f"{span.span_id:016x}"
        status = 500
        response_started = False

        async def receive_body() -> Message:
            message = await receive()
            if capture_json:
                capture.observe(message)
            return message

        async def send_with_id(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                status = message["status"]
                response_started = True
                headers = [(key, value) for key, value in message.get("headers", []) if key.lower() != b"x-request-id"]
                message["headers"] = headers + [(b"x-request-id", request_id.encode())]
            await send(message)

        try:
            await self.app(scope, receive_body, send_with_id)
        except Exception as exc:
            await asyncio.to_thread(
                self.logger.write, "unhandled_exception", "Unhandled request exception",
                request_id=request_id, trace_id=trace_id, span_id=span_id,
                exception_type=type(exc).__name__,
                stack=[f"{Path(frame.filename).name}:{frame.lineno} {frame.name}"
                       for frame in traceback.extract_tb(exc.__traceback__)],
            )
            if response_started:
                raise
            response = error_response(INTERNAL_ERROR)
            await response(scope, receive_body, send_with_id)
        finally:
            route_value: object = getattr(scope.get("route"), "path", "/[unmatched]")
            route = "/[unmatched]"
            if isinstance(route_value, str):
                route = route_value
            await self.log_completion(request, route, capture, capture_json, status, {
                "method": request.method, "status_code": status,
                "duration_ms": round((monotonic() - start) * 1000, 2),
                "request_id": request_id, "trace_id": trace_id, "span_id": span_id,
            })
