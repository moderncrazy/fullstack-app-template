import json
from urllib.parse import urlencode

from starlette.types import Message

from app.infrastructure.config.models import LoggingSettings

REDACTED = "[REDACTED]"


def normalize(key: str) -> str:
    return key.lower().replace("_", "").replace("-", "")


def sensitive(key: str, settings: LoggingSettings) -> bool:
    name = normalize(key)
    return any(normalize(term) in name for term in settings.sensitive_fields)


def redact(value: object, settings: LoggingSettings, protected: bool = False, depth: int = 0) -> object:
    if depth > 64:
        return REDACTED
    if isinstance(value, dict):
        result: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("JSON field name must be a string")
            result[key] = redact(item, settings, protected or sensitive(key, settings), depth + 1)
        return result
    if isinstance(value, list):
        return [redact(item, settings, protected, depth + 1) for item in value]
    if protected:
        return REDACTED
    return value


def query_fields(pairs: list[tuple[str, str]], settings: LoggingSettings) -> tuple[str, dict[str, list[str]]]:
    clean = []
    params: dict[str, list[str]] = {}
    for key, value in pairs:
        if sensitive(key, settings):
            value = REDACTED
        clean.append((key, value))
        params.setdefault(key, []).append(value)
    return urlencode(clean), params


class BodyCapture:
    def __init__(self, settings: LoggingSettings) -> None:
        self.settings = settings
        self.data = bytearray()
        self.complete = False
        self.overflow = False

    def observe(self, message: Message) -> None:
        if message["type"] != "http.request" or self.overflow:
            return
        chunk = message.get("body", b"")
        if len(self.data) + len(chunk) > self.settings.max_request_body_bytes:
            self.data.clear()
            self.overflow = True
            return
        self.data.extend(chunk)
        self.complete = not message.get("more_body", False)

    def parameters(self) -> object:
        if self.overflow:
            return {"_body": "[OMITTED: size limit]"}
        if not self.complete:
            return {"_body": "[OMITTED: not consumed]"}
        if not self.data:
            return {}
        try:
            return redact(json.loads(self.data), self.settings)
        except (ValueError, UnicodeError, RecursionError):
            return {"_body": "[OMITTED: invalid JSON]"}
