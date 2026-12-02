from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel


class DashboardStats(BaseModel):
    """Core counts displayed on the GeoPredict Dashboard."""

    total_regions: int
    total_provinces: int
    available_datasets: int
    completed_analyses: int


class RegionalOverview(BaseModel):
    """Geographic and demographic overview backed by actual loaded datasets."""

    psgc_code: str
    name: str
    geo_level: str
    area_km2: Optional[float] = None
    province_count: int
    municipality_count: int
    population: Optional[int] = None
    population_growth: Optional[float] = None
    population_density: Optional[float] = None
    has_population_data: bool = False


class RecentActivityItem(BaseModel):
    """Combined recent analysis or prediction activity record."""

    id: str
    activity_type: Literal["analysis", "prediction"]
    title: str
    location_name: str
    region_psgc_code: Optional[str] = None
    status: str
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    """Complete Phase 4 dashboard summary payload."""

    stats: DashboardStats
    regional_overview: RegionalOverview
    recent_activities: List[RecentActivityItem]
    database_connected: bool


class ChoroplethRegionItem(BaseModel):
    """Single region metric for map choropleth and ranking."""

    psgc_code: str
    name: str
    value: float
    formatted_value: str
    growth_pct: Optional[float] = None
    area_km2: Optional[float] = None


class ChoroplethResponse(BaseModel):
    """Regional choropleth dataset for the Philippines map."""

    metric: str
    label: str
    unit: str
    year: int
    items: List[ChoroplethRegionItem]
