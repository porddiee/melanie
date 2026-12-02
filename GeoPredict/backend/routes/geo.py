from typing import Any, Dict, Optional

from fastapi import APIRouter, Query

from schemas.geo import GeoLocationListResponse, GeoValidationReport
from services.geo_service import (
    get_all_regions,
    get_boundaries,
    list_municipalities,
    list_provinces,
)
from services.geo_validation_service import validate_psgc_dataset

router = APIRouter(tags=["Geographic Reference"])


@router.get("/regions", response_model=GeoLocationListResponse, summary="List 18 Philippine regions")
async def get_regions() -> GeoLocationListResponse:
    """Return all 18 official Philippine administrative regions."""
    items = get_all_regions()
    return GeoLocationListResponse(count=len(items), items=items)


@router.get("/provinces", response_model=GeoLocationListResponse, summary="List provinces by region")
async def get_provinces(
    region_code: Optional[str] = Query(
        default=None,
        description="Optional 10-digit region PSGC code to filter provinces",
    ),
) -> GeoLocationListResponse:
    """Return provinces and NCR districts, optionally filtered by region PSGC code."""
    items = list_provinces(region_code=region_code)
    return GeoLocationListResponse(count=len(items), items=items)


@router.get(
    "/municipalities",
    response_model=GeoLocationListResponse,
    summary="List cities and municipalities",
)
@router.get(
    "/cities",
    response_model=GeoLocationListResponse,
    summary="List cities and municipalities",
)
async def get_municipalities(
    province_code: Optional[str] = Query(
        default=None,
        description="Optional 10-digit province/district PSGC code",
    ),
    region_code: Optional[str] = Query(
        default=None,
        description="Optional 10-digit region PSGC code",
    ),
) -> GeoLocationListResponse:
    """Return cities and municipalities filtered by province or region PSGC code."""
    items = list_municipalities(province_code=province_code, region_code=region_code)
    return GeoLocationListResponse(count=len(items), items=items)


@router.get("/boundaries", summary="Get GeoJSON boundaries")
async def get_geo_boundaries(
    level: str = Query(default="region", description="Boundary level: 'region' or 'province'"),
    region_code: Optional[str] = Query(
        default=None,
        description="Optional 10-digit region PSGC code",
    ),
) -> Dict[str, Any]:
    """Return GeoJSON FeatureCollection for Philippine regions or provinces."""
    return get_boundaries(level=level, region_code=region_code)


@router.get("/validate", response_model=GeoValidationReport, summary="Validate PSGC integrity")
async def validate_geo_data() -> GeoValidationReport:
    """Run PSGC hierarchy, duplicate code, name, and GeoJSON geometry checks."""
    return validate_psgc_dataset()
