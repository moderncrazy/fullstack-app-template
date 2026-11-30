from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.core.config import Settings
from app.features.system.api.status import router
from app.infrastructure.request_log import JsonLines, RequestLogging
from app.infrastructure.responses import ApiError, application_error, http_error, validation_error
from app.infrastructure.telemetry import configure_tracing


def create_app() -> FastAPI:
    settings = Settings.from_environment()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        yield
        if provider is not None:
            provider.shutdown()

    application = FastAPI(title="Fullstack Backend", version="0.1.0", lifespan=lifespan)
    application.state.settings = settings
    application.add_exception_handler(ApiError, application_error)
    application.add_exception_handler(RequestValidationError, validation_error)
    application.add_exception_handler(HTTPException, http_error)
    application.add_middleware(RequestLogging, logger=JsonLines(settings.environment))
    application.include_router(router)
    provider = configure_tracing(application, settings)
    return application
