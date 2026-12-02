from typing import Literal

from pydantic import BaseModel, Field

from app.infrastructure.schemas.responses import SuccessResponse


class StatusData(BaseModel):
    status: Literal["healthy", "ready"]


class StatusResponse(SuccessResponse[StatusData]):
    pass


class SystemStatusResponse(SuccessResponse[StatusData]):
    pass


class VersionData(BaseModel):
    service: Literal["backend", "frontend"]
    version: str
    commit_sha: str = Field(pattern=r"^(?:[0-9a-f]{40}|unknown)$")


class VersionResponse(SuccessResponse[VersionData]):
    pass
