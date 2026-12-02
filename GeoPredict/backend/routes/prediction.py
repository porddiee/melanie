from fastapi import APIRouter, Depends, Query

from app.config import Settings, get_settings
from schemas.datasets import DatasetCategory
from schemas.prediction import (
    PredictionHistoryResponse,
    PredictionOptionsResponse,
    PredictionRequest,
    PredictionResponse,
)
from services.prediction_service import (
    get_prediction_history,
    get_prediction_options,
    run_regional_prediction,
)

router = APIRouter(prefix="/prediction", tags=["Regional Prediction"])


@router.get(
    "/options",
    response_model=PredictionOptionsResponse,
    summary="Get available prediction indicators",
)
async def prediction_options(
    category: DatasetCategory = Query(...),
    settings: Settings = Depends(get_settings),
) -> PredictionOptionsResponse:
    """Return available indicators and year bounds for prediction."""
    return get_prediction_options(settings=settings, category=category)


@router.post(
    "/run",
    response_model=PredictionResponse,
    summary="Generate regional prediction",
)
async def run_prediction(
    payload: PredictionRequest,
    settings: Settings = Depends(get_settings),
) -> PredictionResponse:
    """Train Scikit-learn forecaster on historical data and return estimates."""
    return run_regional_prediction(settings=settings, payload=payload)


@router.get(
    "/history",
    response_model=PredictionHistoryResponse,
    summary="List recent regional prediction runs",
)
async def prediction_history(
    limit: int = Query(default=20, ge=1, le=100),
    settings: Settings = Depends(get_settings),
) -> PredictionHistoryResponse:
    """Return recent prediction history records with evaluation metrics."""
    items = get_prediction_history(settings=settings, limit=limit)
    return PredictionHistoryResponse(count=len(items), items=items)
