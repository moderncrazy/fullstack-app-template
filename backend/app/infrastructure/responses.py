"""HTTP boundary response construction and public exception translation."""
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.infrastructure.errors.definitions import (
    ERRORS_BY_STATUS, INTERNAL_ERROR, VALIDATION_ERROR, ErrorDefinition,
)
from app.infrastructure.errors.exceptions import BusinessError
from app.infrastructure.schemas.requests import RequestBody as RequestBody
from app.infrastructure.schemas.responses import (
    ErrorResponse as ErrorResponse, ErrorDetail, FieldError, success_response as success_response,
)


REQUEST_ID = {
    "X-Request-ID": {"description": "请求标识", "schema": {"type": "string"}},
}


def error_declaration(*definitions: ErrorDefinition) -> dict[str, object]:
    return {
        "model": ErrorResponse,
        "headers": REQUEST_ID,
        "x-error-codes": [{"code": item.code, "type": item.type} for item in definitions],
    }


def error_response(
    definition: ErrorDefinition, fields: list[FieldError] | None = None, message: str | None = None,
) -> JSONResponse:
    if message is None:
        message = definition.message
    response = ErrorResponse(
        code=definition.code, data=None, error=ErrorDetail(type=definition.type, fields=fields), message=message,
    )
    return JSONResponse(response.model_dump(mode="json"), status_code=definition.http_status)


async def application_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, BusinessError):
        raise TypeError("unexpected exception type at HTTP boundary") from exc
    return error_response(exc.definition, message=exc.message)


async def validation_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise TypeError("unexpected exception type at HTTP boundary") from exc
    fields = [
        FieldError(location=list(item["loc"]), code=item["type"], message="字段值无效")
        for item in exc.errors()
    ]
    return error_response(VALIDATION_ERROR, fields)


async def http_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, HTTPException):
        raise TypeError("unexpected exception type at HTTP boundary") from exc
    definition = ERRORS_BY_STATUS.get(exc.status_code, INTERNAL_ERROR)
    response = error_response(definition)
    if exc.headers:
        response.headers.update(exc.headers)
    return response
