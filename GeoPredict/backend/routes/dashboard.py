from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.config import Settings, get_settings
from schemas.dashboard import ChoroplethResponse, DashboardSummaryResponse
from services.dashboard_service import (
    get_dashboard_choropleth,
    get_dashboard_summary,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
    summary="Get GeoPredict dashboard summary",
)
async def dashboard_summary(
    region_code: Optional[str] = Query(
        default=None,
        description="Optional 10-digit region PSGC code for regional overview",
    ),
    settings: Settings = Depends(get_settings),
) -> DashboardSummaryResponse:
    """Return real database counts, regional overview, and recent activities."""
    return get_dashboard_summary(settings=settings, region_code=region_code)


@router.get(
    "/choropleth",
    response_model=ChoroplethResponse,
    summary="Get regional choropleth metrics",
)
async def dashboard_choropleth(
    metric: str = Query(default="population", description="population, density, or palay"),
    settings: Settings = Depends(get_settings),
) -> ChoroplethResponse:
    """Return regional values for choropleth map shading and top regions ranking."""
    return get_dashboard_choropleth(settings=settings, metric=metric)
