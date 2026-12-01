import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.core.config import Settings
from app.features.system import router
from app.infrastructure.logging.request_log import JsonLines, RequestLogging
from app.infrastructure.responses import application_error, http_error, validation_error
from app.infrastructure.telemetry import configure_tracing
from app.infrastructure.openapi import ContractApplication
from app.infrastructure.errors.exceptions import BusinessError
from app.infrastructure.database.pool import create_pool


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings.load()
    logger = JsonLines(settings.app.name, settings.app.environment, settings.logging)
    pool = create_pool(settings.database)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        await asyncio.to_thread(pool.open, wait=False)
        maintenance = asyncio.create_task(logger.maintenance_loop())
        try:
            yield
        finally:
            await asyncio.to_thread(pool.close)
            maintenance.cancel()
            with suppress(asyncio.CancelledError):
                await maintenance
            await asyncio.to_thread(logger.maintain)
            if provider is not None:
                provider.shutdown()

    docs_url: str | None = None
    redoc_url: str | None = None
    openapi_url: str | None = None
    if settings.api.documentation_enabled(settings.app.environment):
        docs_url = "/docs"
        redoc_url = "/redoc"
        openapi_url = "/openapi.json"
    application = ContractApplication(
        title="Fullstack Backend", version="0.1.0", lifespan=lifespan,
        docs_url=docs_url, redoc_url=redoc_url, openapi_url=openapi_url,
    )
    application.state.database_pool = pool
    application.add_exception_handler(BusinessError, application_error)
    application.add_exception_handler(RequestValidationError, validation_error)
    application.add_exception_handler(HTTPException, http_error)
    application.add_middleware(RequestLogging, logger=logger)
    application.include_router(router)
    provider = configure_tracing(application, settings.telemetry, settings.app.environment)
    return application
