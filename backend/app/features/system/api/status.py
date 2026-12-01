from fastapi import APIRouter, Request

from app.infrastructure.config.models import DatabaseSettings
from app.features.system.schemas.status import StatusData, StatusResponse
from app.features.system.services.readiness import DatabaseUnavailable, database_ready
from app.infrastructure.responses import REQUEST_ID, error_declaration, success_response
from app.infrastructure.errors.definitions import INTERNAL_ERROR, SERVICE_UNAVAILABLE
from app.infrastructure.errors.exceptions import BusinessError

router = APIRouter()
COMMON_RESPONSES: dict[int | str, dict[str, object]] = {
    200: {"headers": REQUEST_ID},
    500: error_declaration(INTERNAL_ERROR),
}


@router.get("/health", operation_id="health", description="检查进程存活", response_model=StatusResponse, responses=COMMON_RESPONSES)
def health() -> StatusResponse:
    """@chain
      step app.infrastructure.schemas.responses.success_response
      result HTTP 200
    """
    return success_response(StatusResponse, StatusData(status="ok"))


@router.get(
    "/ready", operation_id="ready", description="检查 PostgreSQL 就绪状态",
    response_model=StatusResponse, responses=COMMON_RESPONSES | {503: error_declaration(SERVICE_UNAVAILABLE)},
)
def ready(request: Request) -> StatusResponse:
    """@chain
      step app.features.system.services.readiness.database_ready
        step app.infrastructure.database.transaction
          boundary psycopg transaction
        step app.features.system.repositories.postgres.ping_database
          boundary PostgreSQL SELECT 1
      branch database_available
        step app.infrastructure.schemas.responses.success_response
        result HTTP 200
      branch database_unavailable
        step app.infrastructure.responses.application_error
          step app.infrastructure.responses.error_response
        result HTTP 503
    """
    try:
        settings: object = request.app.state.database_settings
        if not isinstance(settings, DatabaseSettings):
            raise RuntimeError("application settings unavailable")
        database_ready(settings)
    except DatabaseUnavailable as exc:
        raise BusinessError(SERVICE_UNAVAILABLE, message="数据库未就绪") from exc
    return success_response(StatusResponse, StatusData(status="ready"))
