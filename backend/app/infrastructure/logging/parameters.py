import json
from urllib.parse import urlencode

from starlette.types import Message

from app.infrastructure.config.models import LoggingSettings

REDACTED = "***"
# Built-in credential protection cannot be disabled or downgraded by runtime config.
CREDENTIAL_FIELDS = (
    "password", "passphrase", "token", "secret", "api_key", "authorization",
    "cookie", "credential", "private_key", "session_id",
)


def normalize(key: str) -> str:
    return key.lower().replace("_", "").replace("-", "")


def mask_mode(key: str, settings: LoggingSettings) -> int:
    name = normalize(key)
    if any(normalize(term) in name for term in (*CREDENTIAL_FIELDS, *settings.sensitive_fields.full)):
        return 2
    if any(normalize(term) in name for term in settings.sensitive_fields.partial):
        return 1
    return 0


def mask_text(value: str, mode: int) -> str:
    if not value or not mode:
        return value
    if mode == 2:
        return REDACTED
    return value[:3] + REDACTED + value[3:][-3:]


def redact_fields(value: dict[str, object], settings: LoggingSettings, mode: int = 0, depth: int = 0) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            raise ValueError("JSON field name must be a string")
        result[key] = redact(item, settings, max(mode, mask_mode(key, settings)), depth + 1)
    return result


def redact(value: object, settings: LoggingSettings, mode: int = 0, depth: int = 0) -> object:
    if depth > 64:
        return REDACTED
    if isinstance(value, dict):
        return redact_fields(value, settings, mode, depth)
    if isinstance(value, (list, tuple)):
        return [redact(item, settings, mode, depth + 1) for item in value]
    if value is None or not mode:
        return value
    if isinstance(value, str):
        return mask_text(value, mode)
    if isinstance(value, (int, float, bool)):
        return mask_text(json.dumps(value), mode)
    return REDACTED


def query_fields(pairs: list[tuple[str, str]], settings: LoggingSettings) -> tuple[str, dict[str, list[str]]]:
    clean = []
    params: dict[str, list[str]] = {}
    for key, value in pairs:
        value = mask_text(value, mask_mode(key, settings))
        clean.append((key, value))
        params.setdefault(key, []).append(value)
    return urlencode(clean), params


def request_parameters(method: str, query: dict[str, list[str]], body: object) -> object:
    if method in ("POST", "PUT", "PATCH"):
        return {"query": query, "body": body}
    return query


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
