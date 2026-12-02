from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from schemas.common import HealthResponse, ReadinessResponse
from services.health_service import get_liveness_status, get_readiness_status

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse, summary="Liveness health check")
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Verify that the GeoPredict API process is running."""
    return get_liveness_status(settings)


@router.get("/ready", response_model=ReadinessResponse, summary="Readiness check")
async def readiness_check(settings: Settings = Depends(get_settings)) -> ReadinessResponse:
    """Verify ML stack availability and database/Supabase configuration state."""
    return get_readiness_status(settings)
