"""FastAPI router package."""

from app.api.admin import router as admin_router
from app.api.health import router as health_router
from app.api.profiles import router as profiles_router

__all__ = ["admin_router", "health_router", "profiles_router"]
