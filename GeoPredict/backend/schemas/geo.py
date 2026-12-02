from typing import List, Optional

from pydantic import BaseModel, Field


class GeoLocationItem(BaseModel):
    """Canonical PSGC geographic location record."""

    psgc_code: str = Field(..., description="10-digit zero-padded PSGC code")
    name: str = Field(..., description="Official PSGC geographic name")
    geo_level: str = Field(..., description="PSGC level (Country, Reg, Prov, Dist, City, Mun, SubMun, SGU)")
    parent_psgc_code: Optional[str] = Field(default=None, description="Parent 10-digit PSGC code")
    region_psgc_code: Optional[str] = Field(default=None, description="Owning region PSGC code")
    province_psgc_code: Optional[str] = Field(default=None, description="Owning province/district PSGC code")
    area_km2: Optional[float] = Field(default=None, description="Area in square kilometers")
    has_boundary: bool = Field(default=False, description="Whether GeoJSON boundary geometry is available")


class GeoLocationListResponse(BaseModel):
    """Envelope for a list of PSGC geographic locations."""

    count: int
    items: List[GeoLocationItem]


class GeoValidationIssue(BaseModel):
    """Single validation finding from PSGC and GeoJSON integrity checks."""

    category: str
    severity: str
    psgc_code: Optional[str] = None
    message: str


class GeoValidationReport(BaseModel):
    """Summary report for Philippine PSGC hierarchy and boundary validation."""

    valid: bool
    region_count: int
    province_count: int
    adm2_total_count: int
    municipality_count: int
    duplicate_psgc_count: int
    missing_parent_count: int
    invalid_name_count: int
    missing_geometry_count: int
    hierarchy_error_count: int
    issues: List[GeoValidationIssue]
