import json
import sys
import traceback
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import urlencode
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import Request, Response
from opentelemetry import trace
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.infrastructure.responses import error_response

MAX_LOG_BYTES = 20_000_000


class JsonLines:
    def __init__(self, environment: str, directory: Path = Path("logs")) -> None:
        self.environment = environment
        self.path = directory / "app.log"
        self.lock = Lock()

    def write(self, event: str, message: str, **fields: str | float | int | dict | list | None) -> None:
        now = datetime.now(UTC)
        level = "INFO"
        if event == "unhandled_exception":
            level = "ERROR"
        data = {
            "timestamp": now.isoformat(), "level": level, "service": "backend",
            "environment": self.environment, "event": event, "message": message, **fields,
        }
        line = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        with self.lock:
            print(line, end="", flush=True)
            try:
                self.append(line.encode(), now)
            except OSError:
                print(json.dumps({
                    "timestamp": now.isoformat(), "level": "ERROR", "service": "backend",
                    "environment": self.environment, "event": "log_file_error",
                    "message": "Unable to write app.log",
                }), file=sys.stdout, flush=True)

    def append(self, line: bytes, now: datetime) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            stat = self.path.stat()
            previous = datetime.fromtimestamp(stat.st_mtime, UTC)
            if stat.st_size and (previous.date() != now.date() or stat.st_size + len(line) > MAX_LOG_BYTES):
                archive = self.path.with_name(f"app-{now:%Y%m%dT%H%M%S%f}-{uuid4().hex}.zip")
                pending = archive.with_suffix(".tmp")
                with ZipFile(pending, "w", ZIP_DEFLATED) as zipped:
                    zipped.write(self.path, "app.log")
                pending.replace(archive)
                self.path.unlink()
        for archive in self.path.parent.glob("app-*.zip"):
            if datetime.fromtimestamp(archive.stat().st_mtime, UTC) < now - timedelta(days=7):
                archive.unlink()
        with self.path.open("ab") as output:
            output.write(line)


class RequestLogging:
    def __init__(self, app: ASGIApp, logger: JsonLines) -> None:
        self.app = app
        self.logger = logger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        request_id = uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        start = monotonic()
        span = trace.get_current_span().get_span_context()
        trace_id = None
        span_id = None
        if span.is_valid:
            trace_id = f"{span.trace_id:032x}"
            span_id = f"{span.span_id:016x}"
        status = 500
        response_started = False

        async def send_with_id(message: Message) -> None:
            nonlocal status, response_started
            if message["type"] == "http.response.start":
                status = message["status"]
                response_started = True
                message["headers"] = list(message.get("headers", [])) + [
                    (b"x-request-id", request_id.encode()),
                ]
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            self.logger.write(
                "unhandled_exception", "Unhandled request exception", request_id=request_id,
                trace_id=trace_id, span_id=span_id, exception_type=type(exc).__name__,
                stack=[f"{Path(frame.filename).name}:{frame.lineno} {frame.name}"
                       for frame in traceback.extract_tb(exc.__traceback__)],
            )
            if response_started:
                raise
            response: Response = error_response(500, 50000, "INTERNAL_ERROR", "服务内部错误")
            await response(scope, receive, send_with_id)
        finally:
            route = getattr(scope.get("route"), "path", "/[unmatched]")
            pairs = [(key, "[REDACTED]") for key, _ in request.query_params.multi_items()]
            url = route
            if pairs:
                url = f"{route}?{urlencode(pairs)}"
            params: dict[str, list[str]] = {}
            for key, value in pairs:
                params.setdefault(key, []).append(value)
            self.logger.write(
                "http_request", "Request completed", method=request.method, url=url,
                params=params, status_code=status, duration_ms=round((monotonic() - start) * 1000, 2),
                request_id=request_id, trace_id=trace_id, span_id=span_id,
            )
