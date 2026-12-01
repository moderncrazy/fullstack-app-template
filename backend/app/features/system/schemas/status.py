from typing import Literal

from pydantic import BaseModel

from app.infrastructure.schemas.responses import SuccessResponse


class StatusData(BaseModel):
    status: Literal["ok", "ready"]


class StatusResponse(SuccessResponse[StatusData]):
    pass
