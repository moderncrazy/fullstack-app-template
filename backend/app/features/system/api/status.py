from fastapi import APIRouter, Request
from opentelemetry.instrumentation.utils import suppress_instrumentation

from app.features.system.schemas.status import StatusData, StatusResponse, SystemStatusResponse, VersionData, VersionResponse
from app.features.system.services.readiness import DatabaseUnavailable, database_ready
from app.infrastructure.responses import REQUEST_ID, error_declaration, success_response
from app.infrastructure.errors.definitions import INTERNAL_ERROR, SERVICE_UNAVAILABLE
from app.infrastructure.errors.exceptions import BusinessError
from app.features.system.services.version import get_application_version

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
    return success_response(StatusResponse, StatusData(status="healthy"))


@router.get(
    "/ready", operation_id="ready", description="检查 PostgreSQL 就绪状态",
    response_model=StatusResponse, responses=COMMON_RESPONSES | {503: error_declaration(SERVICE_UNAVAILABLE)},
)
def ready(request: Request) -> StatusResponse:
    """@chain
      boundary OpenTelemetry instrumentation suppression for machine probes
      step app.features.system.api.status.check_database
        step app.features.system.services.readiness.database_ready
          step app.infrastructure.database.transaction
            boundary psycopg_pool connection and transaction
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
    # Excluding the HTTP span alone still permits an instrumented SQL root span.
    with suppress_instrumentation():
        check_database(request)
    return success_response(StatusResponse, StatusData(status="ready"))


def check_database(request: Request) -> None:
    try:
        database: object = request.app.state.database_pool
        database_ready(database)
    except DatabaseUnavailable as exc:
        raise BusinessError(SERVICE_UNAVAILABLE, message="数据库未就绪") from exc


@router.get(
    "/api/v1/system/status", operation_id="system_status", summary="System Status", tags=["system"],
    description="查询应用及 PostgreSQL 就绪状态（正常可追踪请求）",
    response_model=SystemStatusResponse, responses=COMMON_RESPONSES | {503: error_declaration(SERVICE_UNAVAILABLE)},
)
def system_status(request: Request) -> SystemStatusResponse:
    """@chain
      step app.features.system.api.status.check_database
        step app.features.system.services.readiness.database_ready
          step app.infrastructure.database.transaction
            boundary psycopg_pool connection and transaction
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
    check_database(request)
    return success_response(SystemStatusResponse, StatusData(status="ready"))


@router.get(
    "/version", operation_id="version", description="查询当前应用版本及构建来源",
    response_model=VersionResponse, responses=COMMON_RESPONSES,
)
def version() -> VersionResponse:
    """@chain
      step app.features.system.services.version.get_application_version
        step app.infrastructure.build_info.read_build_info
          boundary Read immutable build metadata or local project manifest
      step app.infrastructure.schemas.responses.success_response
      result HTTP 200
    """
    application_version, commit_sha = get_application_version()
    return success_response(VersionResponse, VersionData(
        service="backend", version=application_version, commit_sha=commit_sha,
    ))
