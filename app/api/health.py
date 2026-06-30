"""Health check API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from app.utils.metrics import metrics_registry

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/ready")
def ready() -> dict[str, str]:
    return {"status": "ready"}


@router.get("/metrics")
def metrics() -> dict:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "app": "dev-profile-unifier",
        "metrics": metrics_registry.snapshot(),
    }
