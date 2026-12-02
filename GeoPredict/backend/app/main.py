from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from routes.analysis import router as analysis_router
from routes.dashboard import router as dashboard_router
from routes.datasets import router as datasets_router
from routes.geo import router as geo_router
from routes.health import router as health_router
from routes.prediction import router as prediction_router
from utils.exceptions import register_exception_handlers
from utils.logging import configure_logging


def create_app() -> FastAPI:
    """Create and configure the GeoPredict FastAPI application."""
    settings = get_settings()
    configure_logging(debug=settings.debug)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Philippine geographic analytics and regional prediction API.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/", tags=["Root"])
    async def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "status": "running",
        }

    app.include_router(health_router, prefix="/api/v1")
    app.include_router(geo_router, prefix="/api/v1/geo")
    app.include_router(geo_router, prefix="/api/v1/geography")
    app.include_router(dashboard_router, prefix="/api/v1")
    app.include_router(datasets_router, prefix="/api/v1")
    app.include_router(analysis_router, prefix="/api/v1")
    app.include_router(prediction_router, prefix="/api/v1")

    return app


app = create_app()
