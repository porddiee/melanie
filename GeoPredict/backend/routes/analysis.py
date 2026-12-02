from fastapi import APIRouter, Depends, Query

from app.config import Settings, get_settings
from schemas.analysis import (
    AnalysisHistoryResponse,
    AnalysisOptionsResponse,
    AnalysisRequest,
    AnalysisResponse,
)
from schemas.datasets import DatasetCategory
from services.analysis_service import (
    get_analysis_history,
    get_analysis_options,
    run_geographic_analysis,
)

router = APIRouter(prefix="/analysis", tags=["Geographic Analysis"])


@router.get(
    "/options",
    response_model=AnalysisOptionsResponse,
    summary="Get available analysis indicators and year bounds",
)
async def analysis_options(
    category: DatasetCategory = Query(...),
    settings: Settings = Depends(get_settings),
) -> AnalysisOptionsResponse:
    """Return available indicators and year range for a category."""
    return get_analysis_options(settings=settings, category=category)


@router.post(
    "/run",
    response_model=AnalysisResponse,
    summary="Run geographic analysis for a Philippine location",
)
async def run_analysis(
    payload: AnalysisRequest,
    settings: Settings = Depends(get_settings),
) -> AnalysisResponse:
    """Execute geographic analysis using stored datasets and PSGC hierarchy."""
    return run_geographic_analysis(settings=settings, payload=payload)


@router.get(
    "/history",
    response_model=AnalysisHistoryResponse,
    summary="List recent geographic analysis runs",
)
async def analysis_history(
    limit: int = Query(default=20, ge=1, le=100),
    settings: Settings = Depends(get_settings),
) -> AnalysisHistoryResponse:
    """Return recent analysis history records from PostgreSQL."""
    items = get_analysis_history(settings=settings, limit=limit)
    return AnalysisHistoryResponse(count=len(items), items=items)
