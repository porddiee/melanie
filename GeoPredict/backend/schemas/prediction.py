from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from schemas.analysis import AnalysisDataSource, HistoricalPoint
from schemas.datasets import DatasetCategory
from schemas.geo import GeoLocationItem

HorizonYears = Literal[1, 3, 5, 10]


class PredictionRequest(BaseModel):
    """Request parameters for generating a regional prediction."""

    psgc_code: str = Field(..., description="10-digit PSGC code")
    category: DatasetCategory
    indicator_name: Optional[str] = Field(default=None)
    horizon_years: HorizonYears = Field(default=5)


class PredictedPoint(BaseModel):
    """Single future estimated data point."""

    year: int
    predicted_value: float
    estimated_growth_pct: Optional[float] = None
    unit: str = ""
    is_estimate: bool = True


class PredictionMetrics(BaseModel):
    """Chronological model evaluation metrics."""

    mae: float
    rmse: float
    r2: Optional[float] = None
    validation_method: str
    training_points: int


class PredictionOptionsResponse(BaseModel):
    """Available prediction indicators for a category."""

    category: str
    indicators: List[str]
    min_year: Optional[int] = None
    max_year: Optional[int] = None


class PredictionResponse(BaseModel):
    """Structured machine learning prediction response."""

    can_predict: bool
    location: GeoLocationItem
    category: str
    indicator_name: str
    unit: str
    horizon_years: int
    historical_series: List[HistoricalPoint]
    predicted_series: List[PredictedPoint]
    model_name: str
    metrics: Optional[PredictionMetrics] = None
    summary: str
    limitations: List[str]
    data_sources: List[AnalysisDataSource]


class PredictionHistoryItem(BaseModel):
    """Saved prediction record joined with model metadata."""

    id: str
    title: str
    region_psgc_code: Optional[str] = None
    location_name: str
    horizon_years: int
    model_name: str
    status: str
    mae: Optional[float] = None
    rmse: Optional[float] = None
    r2: Optional[float] = None
    created_at: datetime


class PredictionHistoryResponse(BaseModel):
    """List of recent prediction records."""

    count: int
    items: List[PredictionHistoryItem]
