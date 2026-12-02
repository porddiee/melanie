from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.config import Settings, get_settings
from schemas.datasets import (
    DatasetDetailResponse,
    DatasetItem,
    DatasetListResponse,
    DatasetPreviewResponse,
)
from services.dataset_service import (
    delete_dataset,
    get_dataset_detail,
    import_dataset,
    list_datasets,
    validate_and_parse_csv,
)

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.get("", response_model=DatasetListResponse, summary="List datasets")
async def get_datasets(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> DatasetListResponse:
    """List datasets with optional search and category filtering."""
    items = list_datasets(settings=settings, search=search, category=category)
    return DatasetListResponse(count=len(items), items=items)


@router.post("/preview", response_model=DatasetPreviewResponse, summary="Preview and validate CSV")
async def preview_csv_dataset(
    file: UploadFile = File(...),
) -> DatasetPreviewResponse:
    """Validate an uploaded CSV file and return a preview without importing."""
    content = await file.read()
    preview, _ = validate_and_parse_csv(filename=file.filename or "upload.csv", content=content)
    return preview


@router.post("/import", response_model=DatasetItem, status_code=201, summary="Confirm and import CSV dataset")
@router.post("/upload", response_model=DatasetItem, status_code=201, summary="Upload and import CSV dataset")
async def confirm_import_dataset(
    file: UploadFile = File(...),
    name: str = Form(...),
    category: str = Form(...),
    source: str = Form(...),
    source_url: str = Form(""),
    coverage: str = Form(...),
    date_range: str = Form(""),
    units: str = Form(""),
    description: str = Form(""),
    is_demonstration: bool = Form(False),
    settings: Settings = Depends(get_settings),
) -> DatasetItem:
    """Validate and import a CSV dataset with full provenance metadata."""
    content = await file.read()
    return import_dataset(
        settings=settings,
        filename=file.filename or "upload.csv",
        content=content,
        name=name,
        category=category,
        source=source,
        source_url=source_url,
        coverage=coverage,
        date_range=date_range,
        units=units,
        description=description,
        is_demonstration=is_demonstration,
    )


@router.get("/{dataset_id}", response_model=DatasetDetailResponse, summary="Get dataset details")
async def get_dataset(
    dataset_id: str,
    settings: Settings = Depends(get_settings),
) -> DatasetDetailResponse:
    """Return dataset provenance metadata and sample records."""
    return get_dataset_detail(settings=settings, dataset_id=dataset_id)


@router.delete("/{dataset_id}", status_code=204, summary="Delete dataset")
async def remove_dataset(
    dataset_id: str,
    settings: Settings = Depends(get_settings),
) -> None:
    """Delete an imported dataset and its records."""
    delete_dataset(settings=settings, dataset_id=dataset_id)
