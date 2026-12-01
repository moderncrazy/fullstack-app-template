"""Explicit wire representations for exact numeric and temporal values."""
import re
from datetime import UTC, date, datetime, time
from uuid import UUID
from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field, PlainSerializer, WithJsonSchema

BIGINT_MAX = 9223372036854775807
ID_PATTERN = r"^[1-9][0-9]{0,18}$"
DECIMAL_PATTERN = r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$"
DATETIME_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"


def parse_id(value: object) -> int:
    if not isinstance(value, str) or not re.fullmatch(ID_PATTERN, value):
        raise ValueError("ID must be a positive decimal string")
    number = int(value)
    if number > BIGINT_MAX:
        raise ValueError("ID exceeds bigint range")
    return number


def serialize_id(value: int) -> str:
    return str(value)


BigIntId = Annotated[
    int, BeforeValidator(parse_id),
    PlainSerializer(serialize_id, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": ID_PATTERN, "format": "bigint-id"}),
]


def parse_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal) and value.is_finite():
        return value
    if not isinstance(value, str) or not re.fullmatch(DECIMAL_PATTERN, value):
        raise ValueError("Decimal must be a finite decimal string")
    return Decimal(value)


def serialize_decimal(value: Decimal) -> str:
    return format(value, "f")


DecimalString = Annotated[
    Decimal, BeforeValidator(parse_decimal),
    PlainSerializer(serialize_decimal, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": DECIMAL_PATTERN, "format": "decimal"}),
]


def parse_datetime(value: object) -> datetime:
    if isinstance(value, str):
        if not re.fullmatch(DATETIME_PATTERN, value):
            raise ValueError("datetime must include an explicit timezone")
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("datetime must include an explicit timezone")
    return value.astimezone(UTC)


def serialize_datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


UtcDateTime = Annotated[
    datetime, BeforeValidator(parse_datetime),
    PlainSerializer(serialize_datetime, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "format": "date-time", "pattern": DATETIME_PATTERN}, mode="validation"),
    WithJsonSchema({"type": "string", "format": "date-time",
                    "pattern": r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"}, mode="serialization"),
]


# Response models receive database integers; request models receive wire strings.
BigIntIdResponse = Annotated[
    int, Field(strict=True, ge=1, le=BIGINT_MAX),
    PlainSerializer(serialize_id, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": ID_PATTERN, "format": "bigint-id"}, mode="serialization"),
]


def parse_date(value: object) -> date:
    if isinstance(value, datetime):
        raise ValueError("date must not contain time")
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(value)


def parse_time(value: object) -> time:
    if isinstance(value, time):
        return value
    if not isinstance(value, str) or not re.fullmatch(r"\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?", value):
        raise ValueError("time must be an ISO time string")
    return time.fromisoformat(value)


def parse_uuid(value: object) -> UUID:
    if isinstance(value, UUID):
        return value
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value):
        raise ValueError("UUID must be a canonical string")
    return UUID(value)


ApiDate = Annotated[date, BeforeValidator(parse_date), WithJsonSchema({"type": "string", "format": "date"})]
ApiTime = Annotated[time, BeforeValidator(parse_time), WithJsonSchema({"type": "string", "format": "time"})]
ApiUuid = Annotated[UUID, BeforeValidator(parse_uuid), WithJsonSchema({"type": "string", "format": "uuid"})]
