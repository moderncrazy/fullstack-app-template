from typing import Generic, TypeVar

from pydantic import BaseModel, Field, model_validator

from app.infrastructure.schemas.requests import RequestQuery

Item = TypeVar("Item")


class PaginationQuery(RequestQuery):
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")


class Pagination(BaseModel):
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)

    @model_validator(mode="after")
    def validate_total_pages(self) -> "Pagination":
        if self.total_pages != (self.total + self.page_size - 1) // self.page_size:
            raise ValueError("total_pages must match total and page_size")
        return self


class PaginatedData(BaseModel, Generic[Item]):
    items: list[Item]
    pagination: Pagination

    @model_validator(mode="after")
    def validate_page(self) -> "PaginatedData[Item]":
        if len(self.items) > self.pagination.page_size:
            raise ValueError("items exceed page_size")
        if self.pagination.page > self.pagination.total_pages and self.items:
            raise ValueError("out-of-range page must be empty")
        return self


class CursorPaginationQuery(RequestQuery):
    cursor: str | None = Field(default=None, description="不透明游标")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")


class CursorPagination(BaseModel):
    next_cursor: str | None
    has_more: bool
    page_size: int = Field(ge=1)

    @model_validator(mode="after")
    def validate_cursor(self) -> "CursorPagination":
        if self.has_more != (self.next_cursor is not None):
            raise ValueError("has_more and next_cursor must agree")
        return self


class CursorPaginatedData(BaseModel, Generic[Item]):
    items: list[Item]
    pagination: CursorPagination

    @model_validator(mode="after")
    def validate_page(self) -> "CursorPaginatedData[Item]":
        if len(self.items) > self.pagination.page_size:
            raise ValueError("items exceed page_size")
        return self
