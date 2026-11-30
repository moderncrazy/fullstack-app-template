from typing import Literal

from pydantic import BaseModel


class StatusData(BaseModel):
    status: Literal["ok", "ready"]


class StatusResponse(BaseModel):
    code: Literal[0]
    data: StatusData
    error: None
    message: str
