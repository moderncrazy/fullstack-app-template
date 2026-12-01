from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

Data = TypeVar("Data")
ResponseModel = TypeVar("ResponseModel", bound=BaseModel)


class SuccessResponse(BaseModel, Generic[Data]):
    code: Literal[0]
    data: Data
    error: None
    message: str


class EmptySuccessResponse(SuccessResponse[None]):
    pass


class FieldError(BaseModel):
    location: list[str | int]
    code: str
    message: str


class ErrorDetail(BaseModel):
    type: str
    fields: list[FieldError] | None


class ErrorResponse(BaseModel):
    code: int = Field(ge=100001, le=999999, strict=True)
    data: None
    error: ErrorDetail
    message: str


def success_response(
    model: type[ResponseModel], data: object, message: str = "成功",
) -> ResponseModel:
    return model.model_validate({"code": 0, "data": data, "error": None, "message": message})
