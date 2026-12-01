"""Public API infrastructure target regressions; no production business routes."""
from typing import Annotated
from enum import Enum
from uuid import UUID
from datetime import date, time
from decimal import Decimal
from datetime import datetime, UTC

import pytest
from fastapi import Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.main import create_app
from app.infrastructure.schemas.requests import RequestBody, RequestQuery
from app.infrastructure.schemas.responses import SuccessResponse, EmptySuccessResponse
from app.infrastructure.schemas.pagination import PaginationQuery, Pagination, PaginatedData, CursorPaginationQuery
from app.infrastructure.schemas.data_types import BigIntId, BigIntIdResponse, DecimalString, UtcDateTime, ApiDate, ApiTime, ApiUuid
from pydantic import Field
from app.infrastructure.errors.definitions import VALIDATION_ERROR, INTERNAL_ERROR, SERVICE_UNAVAILABLE
from app.infrastructure.errors.exceptions import BusinessError


class ExampleRequest(RequestBody):
    count: int
    enabled: bool


class ExampleQuery(RequestQuery):
    count: int


class ExactData(RequestBody):
    object_id: BigIntId
    amount: DecimalString
    created_at: UtcDateTime


class ExampleData(BaseModel):
    count: int


class ExampleResponse(SuccessResponse[ExampleData]):
    pass


def test_strict_body_and_query():
    with pytest.raises(ValidationError):
        ExampleRequest.model_validate({"count": "1", "enabled": True})
    with pytest.raises(ValidationError):
        ExampleRequest.model_validate({"count": 1, "enabled": "true"})
    with pytest.raises(ValidationError):
        ExampleQuery.model_validate({"count": "1", "extra": "bad"})
    assert ExampleQuery.model_validate({"count": "1"}).count == 1


def test_exact_serialization():
    value = ExactData.model_validate({"object_id": "9223372036854775807", "amount": "99.90",
                                     "created_at": "2026-12-01T10:30:00+08:00"})
    assert value.object_id == 9223372036854775807
    assert value.amount == Decimal("99.90")
    assert value.created_at == datetime(2026, 12, 1, 2, 30, tzinfo=UTC)
    assert value.model_dump(mode="json") == {"object_id": "9223372036854775807", "amount": "99.90",
                                            "created_at": "2026-12-01T02:30:00.000Z"}
    for field, bad in [("object_id", 123), ("amount", 1.2), ("created_at", "2026-12-01T02:30:00")]:
        inputs = {"object_id": "1", "amount": "1.20", "created_at": "2026-12-01T02:30:00Z"}
        inputs[field] = bad
        with pytest.raises(ValidationError):
            ExactData.model_validate(inputs)


def test_success_and_pagination():
    assert ExampleResponse(code=0, data=ExampleData(count=1), error=None, message="成功").model_dump() == {
        "code": 0, "data": {"count": 1}, "error": None, "message": "成功"}
    assert EmptySuccessResponse(code=0, data=None, error=None, message="成功").model_dump()["data"] is None
    assert PaginationQuery().model_dump() == {"page": 1, "page_size": 20}
    with pytest.raises(ValidationError):
        PaginationQuery(page_size=101)
    assert CursorPaginationQuery().cursor is None
    page = PaginatedData[ExampleData](items=[], pagination=Pagination(page=1, page_size=20, total=0, total_pages=0))
    assert page.model_dump()["items"] == []


def test_public_errors_and_real_http(tmp_path):
    app = create_app(Settings.load(environ={"TELEMETRY_ENABLED": "false", "LOG_DIRECTORY": str(tmp_path)}))

    @app.get("/example")
    def example(request: Annotated[ExampleQuery, Query()]):
        return {"count": request.count}

    @app.get("/failure")
    def failure():
        raise BusinessError(SERVICE_UNAVAILABLE)

    with TestClient(app) as client:
        assert client.get("/example?count=1").json() == {"count": 1}
        response = client.get("/example?count=1&extra=2")
        assert response.status_code == 422
        assert response.json()["code"] == VALIDATION_ERROR.code == 100001
        response = client.get("/failure")
        assert response.status_code == 503
        assert response.json() == {"code": 100010, "data": None,
                                   "error": {"type": "SERVICE_UNAVAILABLE", "fields": None},
                                   "message": SERVICE_UNAVAILABLE.message}
        assert response.headers["x-request-id"]
    assert INTERNAL_ERROR.code == 100009


class FixtureStatus(str, Enum):
    READY = "ready"
    PENDING = "pending"


class WireRequest(RequestBody):
    on_date: ApiDate
    at_time: ApiTime
    reference: ApiUuid
    status: Annotated[FixtureStatus, Field(strict=False)]


class IdResponse(BaseModel):
    object_id: BigIntIdResponse


def test_wire_dates_uuid_enum_and_internal_response_id():
    inputs = {"on_date": "2026-12-01", "at_time": "10:30:00",
              "reference": "550e8400-e29b-41d4-a716-446655440000", "status": "ready"}
    value = WireRequest.model_validate(inputs)
    assert value.on_date == date(2026, 12, 1)
    assert value.at_time == time(10, 30)
    assert value.reference == UUID(inputs["reference"])
    assert value.status == FixtureStatus.READY
    assert value.model_dump(mode="json") == inputs
    for field, invalid in [("on_date", 1764547200), ("at_time", 37800), ("reference", 123), ("status", "unknown")]:
        with pytest.raises(ValidationError):
            WireRequest.model_validate({**inputs, field: invalid})
    response = IdResponse(object_id=9223372036854775807)
    assert response.model_dump(mode="json") == {"object_id": "9223372036854775807"}
    with pytest.raises(ValidationError):
        IdResponse(object_id=9223372036854775808)
    assert IdResponse.model_json_schema(mode="serialization")["properties"]["object_id"]["type"] == "string"
