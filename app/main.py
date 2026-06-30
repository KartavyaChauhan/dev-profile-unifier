from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin_router, health_router, profiles_router
from app.api.exceptions import APIException
from app.schemas.response import APIErrorDetail, APIErrorResponse
from app.utils.metrics import metrics_registry

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Dev Profile Unifier API",
        description="API for ingestion, entity resolution, canonical profile building, and review orchestration.",
        version="1.0.0",
        openapi_tags=[
            {"name": "health", "description": "Health and readiness checks."},
            {
                "name": "profiles",
                "description": "Public profile and pipeline endpoints.",
            },
            {"name": "admin", "description": "Admin diagnostics and operations views."},
        ],
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        started = time.perf_counter()
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        response = None
        success = False
        try:
            response = await call_next(request)
            success = response.status_code < 500
            return response
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            route = request.url.path
            metrics_registry.record_request(
                route, duration_ms=duration_ms, success=success
            )
            logger.info(
                "request_completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": route,
                    "status_code": response.status_code if response else 500,
                    "duration_ms": round(duration_ms, 2),
                },
            )
            if response is not None:
                response.headers["X-Request-ID"] = request_id

    @app.exception_handler(APIException)
    async def api_exception_handler(
        request: Request, exc: APIException
    ) -> JSONResponse:
        payload = APIErrorResponse(
            error=APIErrorDetail(
                code=exc.code,
                message=exc.message,
                request_id=getattr(request.state, "request_id", None),
                details=exc.details,
            )
        )
        return JSONResponse(
            status_code=exc.status_code, content=payload.model_dump(mode="json")
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        payload = APIErrorResponse(
            error=APIErrorDetail(
                code="validation_error",
                message="Request validation failed.",
                request_id=getattr(request.state, "request_id", None),
                details={"errors": exc.errors()},
            )
        )
        return JSONResponse(status_code=422, content=payload.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception(
            "unhandled_exception",
            extra={"request_id": getattr(request.state, "request_id", None)},
        )
        payload = APIErrorResponse(
            error=APIErrorDetail(
                code="internal_error",
                message="An unexpected error occurred.",
                request_id=getattr(request.state, "request_id", None),
            )
        )
        return JSONResponse(status_code=500, content=payload.model_dump(mode="json"))

    @app.get("/")
    def root() -> dict[str, str]:
        return {"message": "Dev Profile Unifier API"}

    app.include_router(health_router)
    app.include_router(profiles_router)
    app.include_router(admin_router)

    return app


app = create_app()
