from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from typing import TypeVar
from starlette.exceptions import HTTPException


class RequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


def success_response(model: type[ResponseModel], data: BaseModel, message: str = "成功") -> ResponseModel:
    return model.model_validate({"code": 0, "data": data, "error": None, "message": message})


class FieldError(BaseModel):
    location: list[str | int]
    code: str
    message: str


class ErrorDetail(BaseModel):
    type: str
    fields: list[FieldError] | None = None


class ErrorResponse(BaseModel):
    code: int
    data: None
    error: ErrorDetail
    message: str


class ApiError(Exception):
    def __init__(self, status: int, code: int, kind: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.kind = kind
        self.message = message


def error_response(
    status: int, code: int, kind: str, message: str, fields: list[FieldError] | None = None,
) -> JSONResponse:
    response = ErrorResponse(code=code, data=None, error=ErrorDetail(type=kind, fields=fields), message=message)
    return JSONResponse(response.model_dump(exclude_none=True) | {"data": None}, status_code=status)


async def application_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ApiError):
        raise TypeError("unexpected exception type at HTTP boundary") from exc
    return error_response(exc.status, exc.code, exc.kind, exc.message)


async def validation_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise TypeError("unexpected exception type at HTTP boundary") from exc
    fields = [
        FieldError(location=list(item["loc"]), code=item["type"], message="字段值无效")
        for item in exc.errors()
    ]
    return error_response(422, 10001, "VALIDATION_ERROR", "请求参数校验失败", fields)


async def http_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, HTTPException):
        raise TypeError("unexpected exception type at HTTP boundary") from exc
    response = error_response(exc.status_code, exc.status_code, "HTTP_ERROR", "请求失败")
    if exc.headers:
        response.headers.update(exc.headers)
    return response


REQUEST_ID = {
    "X-Request-ID": {"description": "请求标识", "schema": {"type": "string"}},
}
