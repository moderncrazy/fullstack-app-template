from fastapi import APIRouter, Request

from app.features.system.schemas.status import StatusData, StatusResponse
from app.features.system.services.readiness import DatabaseUnavailable, database_ready
from app.infrastructure.responses import ApiError, ErrorResponse, REQUEST_ID

router = APIRouter()
COMMON_RESPONSES = {
    200: {"headers": REQUEST_ID},
    500: {"model": ErrorResponse, "headers": REQUEST_ID},
}


@router.get("/health", operation_id="health", description="检查进程存活", responses=COMMON_RESPONSES)
def health() -> StatusResponse:
    """@chain
      result HTTP 200
    """
    return StatusResponse(code=0, data=StatusData(status="ok"), error=None, message="成功")


@router.get(
    "/ready", operation_id="ready", description="检查 PostgreSQL 就绪状态",
    responses=COMMON_RESPONSES | {503: {"model": ErrorResponse, "headers": REQUEST_ID}},
)
def ready(request: Request) -> StatusResponse:
    """@chain
      step app.features.system.services.readiness.database_ready
        step app.infrastructure.database.transaction
          boundary psycopg transaction
        step app.features.system.repositories.postgres.ping_database
          boundary PostgreSQL SELECT 1
      branch database_available
        result HTTP 200
      branch database_unavailable
        result HTTP 503
    """
    try:
        database_ready(request.app.state.settings.database_url)
    except DatabaseUnavailable as exc:
        raise ApiError(503, 50301, "DATABASE_UNAVAILABLE", "数据库未就绪") from exc
    return StatusResponse(code=0, data=StatusData(status="ready"), error=None, message="成功")
