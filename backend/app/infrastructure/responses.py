from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException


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


async def application_error(request: Request, exc: ApiError) -> JSONResponse:
    return error_response(exc.status, exc.code, exc.kind, exc.message)


async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = [
        FieldError(location=list(item["loc"]), code=item["type"], message="字段值无效")
        for item in exc.errors()
    ]
    return error_response(422, 10001, "VALIDATION_ERROR", "请求参数校验失败", fields)


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    response = error_response(exc.status_code, exc.status_code, "HTTP_ERROR", "请求失败")
    if exc.headers:
        response.headers.update(exc.headers)
    return response


REQUEST_ID = {
    "X-Request-ID": {"description": "请求标识", "schema": {"type": "string"}},
}
