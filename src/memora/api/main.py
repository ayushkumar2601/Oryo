"""FastAPI application entrypoint and centralized exception handling."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from memora import __version__
from memora.api.middleware import RequestContextMiddleware
from memora.api.routers import (
    agents,
    attempts,
    auth,
    evaluations,
    handoffs,
    health,
    members,
    memory,
    projects,
    sessions,
)
from memora.config.settings import BackendSettings, load_backend_settings
from memora.core.exceptions import (
    ConfigurationError,
    GeniffyAuthError,
    GeniffyConnectionError,
    GeniffyIntegrationError,
    GeniffyNotFoundError,
    GeniffyRateLimitError,
    GeniffyTimeoutError,
    GeniffyUsageLimitError,
    GeniffyValidationError,
    SecretContentError,
)
from memora.db.session import create_engine_from_settings, create_session_factory
from memora.schemas.common import ErrorResponse
from memora.services.memory import ApplicationMemoryService
from memora.utils.logging import configure_logging, get_logger, redact_secrets

logger = get_logger(__name__)


def _error_response(
    request: Request,
    *,
    status_code: int,
    message: str,
    code: str,
) -> JSONResponse:
    req_id = getattr(request.state, "request_id", None)
    body = ErrorResponse(
        error=redact_secrets(message),
        code=code,
        request_id=req_id,
    )
    return JSONResponse(status_code=status_code, content=body.model_dump())


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ConfigurationError)
    async def handle_config_error(request: Request, exc: ConfigurationError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            message=str(exc),
            code="configuration_error",
        )

    @app.exception_handler(SecretContentError)
    async def handle_secret_error(request: Request, exc: SecretContentError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            message=str(exc),
            code="secret_content_rejected",
        )

    @app.exception_handler(GeniffyAuthError)
    async def handle_geniffy_auth(request: Request, exc: GeniffyAuthError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_502_BAD_GATEWAY,
            message="Geniffy authentication failed on server.",
            code=exc.code or "geniffy_auth_error",
        )

    @app.exception_handler(GeniffyNotFoundError)
    async def handle_geniffy_not_found(
        request: Request, exc: GeniffyNotFoundError
    ) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_404_NOT_FOUND,
            message=exc.message,
            code=exc.code or "geniffy_not_found",
        )

    @app.exception_handler(GeniffyValidationError)
    async def handle_geniffy_validation(
        request: Request, exc: GeniffyValidationError
    ) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            message=exc.message,
            code=exc.code or "geniffy_validation_error",
        )

    @app.exception_handler(GeniffyRateLimitError)
    async def handle_geniffy_rate(request: Request, exc: GeniffyRateLimitError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            message=exc.message,
            code=exc.code or "geniffy_rate_limited",
        )

    @app.exception_handler(GeniffyUsageLimitError)
    async def handle_geniffy_usage(request: Request, exc: GeniffyUsageLimitError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            message=exc.message,
            code=exc.code or "geniffy_usage_limit",
        )

    @app.exception_handler(GeniffyTimeoutError)
    async def handle_geniffy_timeout(request: Request, exc: GeniffyTimeoutError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            message=exc.message,
            code=exc.code or "geniffy_timeout",
        )

    @app.exception_handler(GeniffyConnectionError)
    async def handle_geniffy_conn(request: Request, exc: GeniffyConnectionError) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_502_BAD_GATEWAY,
            message=exc.message,
            code=exc.code or "geniffy_connection_error",
        )

    @app.exception_handler(GeniffyIntegrationError)
    async def handle_geniffy_generic(
        request: Request, exc: GeniffyIntegrationError
    ) -> JSONResponse:
        return _error_response(
            request,
            status_code=status.HTTP_502_BAD_GATEWAY,
            message=exc.message,
            code=exc.code or "geniffy_error",
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_db_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database operation failed", extra={"error_type": type(exc).__name__})
        return _error_response(
            request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            message="Database operation failed.",
            code="database_error",
        )


def create_app(
    *,
    settings: BackendSettings | None = None,
    engine: Engine | None = None,
    memory_service: ApplicationMemoryService | None = None,
) -> FastAPI:
    """Create and configure the Oryo FastAPI application."""
    resolved_settings = settings or load_backend_settings()
    configure_logging(resolved_settings.memora_log_level)

    owns_engine = engine is None
    resolved_engine = engine or create_engine_from_settings(resolved_settings)
    session_factory = create_session_factory(resolved_engine)

    owns_memory = memory_service is None
    resolved_memory = memory_service or ApplicationMemoryService(resolved_settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            if owns_memory:
                application.state.memory_service.close()
            if owns_engine:
                application.state.engine.dispose()

    application = FastAPI(
        title="Oryo API",
        version=__version__,
        description=(
            "Oryo backend API & PostgreSQL metadata service for shared coding-agent memory "
            "(backed by Geniffy; legacy compatibility package: memora)."
        ),
        lifespan=lifespan,
    )
    application.state.settings = resolved_settings
    application.state.engine = resolved_engine
    application.state.session_factory = session_factory
    application.state.memory_service = resolved_memory

    application.add_middleware(RequestContextMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.memora_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    _register_exception_handlers(application)

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(projects.router)
    application.include_router(members.router)
    application.include_router(agents.router)
    application.include_router(sessions.router)
    application.include_router(attempts.router)
    application.include_router(handoffs.router)
    application.include_router(memory.router)
    application.include_router(evaluations.router)
    return application


def get_app() -> FastAPI:
    """Lazy ASGI factory entrypoint for `uvicorn memora.api.main:app`."""
    return create_app()


app = create_app()
