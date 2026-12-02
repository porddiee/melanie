from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

DatasetCategory = Literal[
    "Population and Demographics",
    "Urban and Regional Development",
    "Climate and Environment",
    "Education and Human Capital",
    "Agriculture and Food Security",
]

ALLOWED_DATASET_CATEGORIES = {
    "Population and Demographics",
    "Urban and Regional Development",
    "Climate and Environment",
    "Education and Human Capital",
    "Agriculture and Food Security",
}


class DatasetItem(BaseModel):
    """Dataset catalog and provenance metadata."""

    id: str
    name: str
    category: str
    source: str
    source_url: str
    coverage: str
    date_range: str
    units: str
    description: str
    file_format: str
    record_count: int
    is_demonstration: bool
    status: str
    created_at: datetime
    updated_at: datetime


class DatasetListResponse(BaseModel):
    """List response for datasets."""

    count: int
    items: List[DatasetItem]


class DatasetValidationErrorItem(BaseModel):
    """Single CSV validation error."""

    row: Optional[int] = None
    column: Optional[str] = None
    code: str
    message: str


class DatasetRecordItem(BaseModel):
    """Single validated geographic indicator record."""

    psgc_code: str
    location_name: str
    indicator_name: str
    year: int
    value: float
    unit: str = ""


class DatasetPreviewResponse(BaseModel):
    """Validation and preview result for an uploaded CSV file."""

    valid: bool
    filename: str
    total_rows: int
    valid_rows: int
    columns: List[str]
    preview_rows: List[DatasetRecordItem]
    errors: List[DatasetValidationErrorItem]
    detected_date_range: str = ""
    detected_indicators: List[str] = Field(default_factory=list)


class DatasetDetailResponse(BaseModel):
    """Detailed dataset view including provenance and sample records."""

    dataset: DatasetItem
    records: List[DatasetRecordItem]
