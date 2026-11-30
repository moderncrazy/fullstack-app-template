import json
import os
from urllib.parse import urlencode

from starlette.types import Message

REDACTED = "[REDACTED]"
MAX_BODY_BYTES = 64 * 1024
SENSITIVE_KEYS = (
    "password", "passphrase", "token", "secret", "apikey", "authorization",
    "cookie", "credential", "privatekey", "sessionid", "creditcard", "passport",
    "idcard", "ssn", "email", "phone",
)


def normalize(key: str) -> str:
    return key.lower().replace("_", "").replace("-", "")


def sensitive(key: str) -> bool:
    name = normalize(key)
    if any(term in name for term in SENSITIVE_KEYS):
        return True
    additional = os.getenv("LOG_SENSITIVE_FIELDS", "").split(",")
    return any(name == normalize(field.strip()) for field in additional if field.strip())


def redact(value: object, protected: bool = False, depth: int = 0) -> object:
    if depth > 64:
        return REDACTED
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            result[key] = redact(item, protected or sensitive(key), depth + 1)
        return result
    if isinstance(value, list):
        return [redact(item, protected, depth + 1) for item in value]
    if protected:
        return REDACTED
    return value


def query_fields(pairs: list[tuple[str, str]]) -> tuple[str, dict[str, list[str]]]:
    clean = []
    params: dict[str, list[str]] = {}
    for key, value in pairs:
        if sensitive(key):
            value = REDACTED
        clean.append((key, value))
        params.setdefault(key, []).append(value)
    return urlencode(clean), params


class BodyCapture:
    def __init__(self) -> None:
        self.data = bytearray()
        self.complete = False
        self.overflow = False

    def observe(self, message: Message) -> None:
        if message["type"] != "http.request" or self.overflow:
            return
        chunk = message.get("body", b"")
        if len(self.data) + len(chunk) > MAX_BODY_BYTES:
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
            return redact(json.loads(self.data))
        except (ValueError, UnicodeError, RecursionError):
            return {"_body": "[OMITTED: invalid JSON]"}
