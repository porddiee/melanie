from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from schemas.datasets import DatasetCategory
from schemas.geo import GeoLocationItem


class AnalysisRequest(BaseModel):
    """Parameters for running a geographic analysis."""

    psgc_code: str = Field(..., description="10-digit PSGC code for target location")
    category: DatasetCategory
    indicator_name: Optional[str] = Field(default=None)
    start_year: Optional[int] = Field(default=None)
    end_year: Optional[int] = Field(default=None)


class AnalysisStatItem(BaseModel):
    """Single computed statistic card item."""

    label: str
    value: str
    unit: str = ""
    note: str = ""


class HistoricalPoint(BaseModel):
    """Single year-value point for historical line charts."""

    year: int
    value: float
    unit: str = ""


class RegionalComparisonItem(BaseModel):
    """Peer location value for bar chart and choropleth comparison."""

    psgc_code: str
    location_name: str
    value: float
    unit: str = ""
    is_selected: bool = False


class AnalysisDataSource(BaseModel):
    """Provenance attribution for datasets used in the analysis."""

    name: str
    source: str
    source_url: str
    date_range: str
    is_demonstration: bool


class AnalysisOptionsResponse(BaseModel):
    """Available indicators and year bounds for an analysis category."""

    category: str
    indicators: List[str]
    min_year: Optional[int] = None
    max_year: Optional[int] = None


class AnalysisResponse(BaseModel):
    """Complete geographic analysis result."""

    has_data: bool
    location: GeoLocationItem
    category: str
    indicator_name: str
    unit: str
    start_year: Optional[int] = None
    end_year: Optional[int] = None
    available_indicators: List[str]
    stats: List[AnalysisStatItem]
    historical_series: List[HistoricalPoint]
    regional_comparisons: List[RegionalComparisonItem]
    summary: str
    data_sources: List[AnalysisDataSource]


class AnalysisHistoryItem(BaseModel):
    """Saved analysis record from PostgreSQL."""

    id: str
    title: str
    region_psgc_code: Optional[str] = None
    province_psgc_code: Optional[str] = None
    location_name: str
    indicator: str
    status: str
    created_at: datetime


class AnalysisHistoryResponse(BaseModel):
    """List of recent analysis records."""

    count: int
    items: List[AnalysisHistoryItem]
