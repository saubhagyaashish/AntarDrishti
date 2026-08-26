import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.storage import ObjectStorageClient
from app.services.ocr_ingestion.router import router as ocr_ingestion_router
from app.services.palm_analysis.router import router as palm_analysis_router
from app.services.payments.router import router as payments_router
from app.services.profile.router import router as profile_router
from app.services.reading_generation.router import router as reading_generation_router
from app.services.teaser.router import router as teaser_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Idempotent — safe to call on every boot (Phase 5 plan §5.8).
    ObjectStorageClient(get_settings()).ensure_bucket_and_lifecycle()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings)
    app = FastAPI(
        title="AntarDrishti API",
        description=(
            "Vedic astrology + palmistry backend. See PROJECT.md in the repo root "
            "for the full architecture doc; this spec covers the request/response "
            "contract for every endpoint below."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.core.cors_allow_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def bind_correlation_id(request: Request, call_next):
        # Every log line emitted while handling this request carries the
        # same request_id, so one request's stage-by-stage story (chart
        # calc, LLM call, ...) can be traced together in aggregated logs.
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=str(uuid.uuid4()))
        return await call_next(request)

    @app.get("/health", tags=["Health"], summary="Liveness check")
    async def health() -> dict[str, str]:
        return {"status": "ok", "environment": settings.core.environment}

    app.include_router(profile_router)
    app.include_router(payments_router)
    app.include_router(reading_generation_router)
    app.include_router(ocr_ingestion_router)
    app.include_router(palm_analysis_router)
    app.include_router(teaser_router)

    return app


app = create_app()
