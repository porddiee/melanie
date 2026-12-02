import io
import math
from typing import Dict, List, Optional, Set, Tuple

import pandas as pd
import psycopg

from app.config import Settings
from schemas.datasets import (
    ALLOWED_DATASET_CATEGORIES,
    DatasetDetailResponse,
    DatasetItem,
    DatasetPreviewResponse,
    DatasetRecordItem,
    DatasetValidationErrorItem,
)
from services.geo_service import (
    get_all_municipalities,
    get_all_provinces,
    get_all_regions,
)
from utils.exceptions import GeoPredictException
from utils.psgc import PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME, normalize_psgc_code

REQUIRED_CSV_COLUMNS = ("psgc_code", "indicator_name", "year", "value")


def _psgc_lookup() -> Dict[str, str]:
    lookup: Dict[str, str] = {PSGC_COUNTRY_CODE: PSGC_COUNTRY_NAME}
    for item in [*get_all_regions(), *get_all_provinces(), *get_all_municipalities()]:
        lookup[item.psgc_code] = item.name
    return lookup


def validate_and_parse_csv(
    filename: str,
    content: bytes,
) -> Tuple[DatasetPreviewResponse, List[DatasetRecordItem]]:
    """Validate CSV structure, PSGC codes, missing values, duplicates, and numeric/date types."""
    errors: List[DatasetValidationErrorItem] = []

    if not filename.lower().endswith(".csv"):
        errors.append(
            DatasetValidationErrorItem(
                code="INVALID_FILE_TYPE",
                message="Only .csv files are accepted for dataset import.",
            )
        )
        return (
            DatasetPreviewResponse(
                valid=False,
                filename=filename,
                total_rows=0,
                valid_rows=0,
                columns=[],
                preview_rows=[],
                errors=errors,
            ),
            [],
        )

    if not content.strip():
        errors.append(
            DatasetValidationErrorItem(
                code="EMPTY_FILE",
                message="The uploaded CSV file is empty.",
            )
        )
        return (
            DatasetPreviewResponse(
                valid=False,
                filename=filename,
                total_rows=0,
                valid_rows=0,
                columns=[],
                preview_rows=[],
                errors=errors,
            ),
            [],
        )

    try:
        text = content.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    except Exception as exc:
        errors.append(
            DatasetValidationErrorItem(
                code="CSV_PARSE_ERROR",
                message=f"Unable to parse CSV file: {exc}",
            )
        )
        return (
            DatasetPreviewResponse(
                valid=False,
                filename=filename,
                total_rows=0,
                valid_rows=0,
                columns=[],
                preview_rows=[],
                errors=errors,
            ),
            [],
        )

    df.columns = [str(c).strip().lower() for c in df.columns]
    columns = list(df.columns)

    missing_cols = [col for col in REQUIRED_CSV_COLUMNS if col not in columns]
    if missing_cols:
        errors.append(
            DatasetValidationErrorItem(
                code="MISSING_REQUIRED_COLUMNS",
                message=f"Missing required column(s): {', '.join(missing_cols)}. Expected: {', '.join(REQUIRED_CSV_COLUMNS)}.",
            )
        )
        return (
            DatasetPreviewResponse(
                valid=False,
                filename=filename,
                total_rows=len(df),
                valid_rows=0,
                columns=columns,
                preview_rows=[],
                errors=errors,
            ),
            [],
        )

    if len(df) == 0:
        errors.append(
            DatasetValidationErrorItem(
                code="NO_DATA_ROWS",
                message="The CSV file contains headers but no data rows.",
            )
        )
        return (
            DatasetPreviewResponse(
                valid=False,
                filename=filename,
                total_rows=0,
                valid_rows=0,
                columns=columns,
                preview_rows=[],
                errors=errors,
            ),
            [],
        )

    psgc_map = _psgc_lookup()
    seen_keys: Set[Tuple[str, str, int]] = set()
    parsed_records: List[DatasetRecordItem] = []

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # 1-based + header row
        raw_psgc = str(row.get("psgc_code", "")).strip()
        indicator_name = str(row.get("indicator_name", "")).strip()
        raw_year = str(row.get("year", "")).strip()
        raw_value = str(row.get("value", "")).strip()
        unit = str(row.get("unit", "")).strip() if "unit" in columns else ""

        row_has_error = False

        # Missing value detection
        for col_name, val in (
            ("psgc_code", raw_psgc),
            ("indicator_name", indicator_name),
            ("year", raw_year),
            ("value", raw_value),
        ):
            if not val:
                row_has_error = True
                errors.append(
                    DatasetValidationErrorItem(
                        row=row_num,
                        column=col_name,
                        code="MISSING_VALUE",
                        message=f"Row {row_num}: '{col_name}' is required and cannot be empty.",
                    )
                )

        if row_has_error:
            continue

        # Geographic code validation
        norm_psgc = normalize_psgc_code(raw_psgc)
        location_name = psgc_map.get(norm_psgc)
        if not location_name:
            row_has_error = True
            errors.append(
                DatasetValidationErrorItem(
                    row=row_num,
                    column="psgc_code",
                    code="INVALID_PSGC_CODE",
                    message=f"Row {row_num}: PSGC code '{raw_psgc}' was not found in the official Philippine PSGC masterlist.",
                )
            )

        # Year / date validation
        parsed_year: Optional[int] = None
        try:
            parsed_year = int(raw_year)
            if parsed_year < 1900 or parsed_year > 2100:
                raise ValueError("Year out of range")
        except ValueError:
            row_has_error = True
            errors.append(
                DatasetValidationErrorItem(
                    row=row_num,
                    column="year",
                    code="INVALID_YEAR",
                    message=f"Row {row_num}: '{raw_year}' is not a valid year (1900-2100).",
                )
            )

        # Numeric validation
        parsed_value: Optional[float] = None
        try:
            parsed_value = float(raw_value.replace(",", ""))
            if not math.isfinite(parsed_value):
                raise ValueError("Non-finite value")
        except ValueError:
            row_has_error = True
            errors.append(
                DatasetValidationErrorItem(
                    row=row_num,
                    column="value",
                    code="INVALID_NUMERIC_VALUE",
                    message=f"Row {row_num}: '{raw_value}' is not a valid finite number.",
                )
            )

        if row_has_error or parsed_year is None or parsed_value is None or not location_name:
            continue

        # Duplicate detection
        dedup_key = (norm_psgc, indicator_name.lower(), parsed_year)
        if dedup_key in seen_keys:
            errors.append(
                DatasetValidationErrorItem(
                    row=row_num,
                    column="psgc_code",
                    code="DUPLICATE_RECORD",
                    message=f"Row {row_num}: Duplicate entry for PSGC {norm_psgc}, indicator '{indicator_name}', year {parsed_year}.",
                )
            )
            continue

        seen_keys.add(dedup_key)
        parsed_records.append(
            DatasetRecordItem(
                psgc_code=norm_psgc,
                location_name=location_name,
                indicator_name=indicator_name,
                year=parsed_year,
                value=parsed_value,
                unit=unit,
            )
        )

    years = sorted({r.year for r in parsed_records})
    detected_date_range = (
        f"{years[0]}" if len(years) == 1 else f"{years[0]}-{years[-1]}"
    ) if years else ""
    detected_indicators = sorted({r.indicator_name for r in parsed_records})

    is_valid = len(errors) == 0 and len(parsed_records) > 0

    return (
        DatasetPreviewResponse(
            valid=is_valid,
            filename=filename,
            total_rows=len(df),
            valid_rows=len(parsed_records),
            columns=columns,
            preview_rows=parsed_records[:10],
            errors=errors[:50],
            detected_date_range=detected_date_range,
            detected_indicators=detected_indicators,
        ),
        parsed_records,
    )


def _row_to_dataset_item(row: tuple) -> DatasetItem:
    return DatasetItem(
        id=str(row[0]),
        name=row[1],
        category=row[2],
        source=row[3],
        source_url=row[4],
        coverage=row[5],
        date_range=row[6],
        units=row[7],
        description=row[8],
        file_format=row[9],
        record_count=int(row[10]),
        is_demonstration=bool(row[11]),
        status=row[12],
        created_at=row[13],
        updated_at=row[14],
    )


def list_datasets(
    settings: Settings,
    search: Optional[str] = None,
    category: Optional[str] = None,
) -> List[DatasetItem]:
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    clauses: List[str] = []
    params: List[object] = []

    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append("(name ILIKE %s OR source ILIKE %s OR coverage ILIKE %s)")
        params.extend([like, like, like])

    if category and category.strip() and category.strip() != "ALL":
        clauses.append("category = %s")
        params.append(category.strip())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT id::text, name, category, source, source_url, coverage,
               date_range, units, description, file_format, record_count,
               is_demonstration, status, created_at, updated_at
        FROM datasets
        {where_sql}
        ORDER BY updated_at DESC, name ASC
    """

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()

    return [_row_to_dataset_item(r) for r in rows]


def get_dataset_detail(settings: Settings, dataset_id: str) -> DatasetDetailResponse:
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id::text, name, category, source, source_url, coverage,
                       date_range, units, description, file_format, record_count,
                       is_demonstration, status, created_at, updated_at
                FROM datasets
                WHERE id::text = %s
                """,
                (dataset_id,),
            )
            ds_row = cur.fetchone()
            if not ds_row:
                raise GeoPredictException("Dataset not found.", "DATASET_NOT_FOUND", 404)

            cur.execute(
                """
                SELECT psgc_code, location_name, indicator_name, year, value, unit
                FROM dataset_records
                WHERE dataset_id::text = %s
                ORDER BY year DESC, location_name ASC
                LIMIT 50
                """,
                (dataset_id,),
            )
            rec_rows = cur.fetchall()

    records = [
        DatasetRecordItem(
            psgc_code=r[0],
            location_name=r[1],
            indicator_name=r[2],
            year=int(r[3]),
            value=float(r[4]),
            unit=r[5],
        )
        for r in rec_rows
    ]
    return DatasetDetailResponse(dataset=_row_to_dataset_item(ds_row), records=records)


def import_dataset(
    settings: Settings,
    *,
    filename: str,
    content: bytes,
    name: str,
    category: str,
    source: str,
    source_url: str,
    coverage: str,
    date_range: str,
    units: str,
    description: str,
    is_demonstration: bool,
) -> DatasetItem:
    if category not in ALLOWED_DATASET_CATEGORIES:
        raise GeoPredictException(
            message=f"Invalid category '{category}'.",
            code="INVALID_CATEGORY",
            status_code=422,
        )

    preview, records = validate_and_parse_csv(filename=filename, content=content)
    if not preview.valid:
        raise GeoPredictException(
            message="Dataset validation failed. Fix all CSV errors before importing.",
            code="INVALID_DATASET",
            status_code=422,
            details=[e.model_dump() for e in preview.errors],
        )

    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    effective_date_range = date_range.strip() or preview.detected_date_range

    try:
        with psycopg.connect(settings.database_url, connect_timeout=15) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO datasets (
                        name, category, source, source_url, coverage,
                        date_range, units, description, file_format,
                        record_count, is_demonstration, status, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'CSV', %s, %s, 'active', NOW())
                    RETURNING id::text, name, category, source, source_url, coverage,
                              date_range, units, description, file_format, record_count,
                              is_demonstration, status, created_at, updated_at
                    """,
                    (
                        name.strip(),
                        category,
                        source.strip(),
                        source_url.strip(),
                        coverage.strip(),
                        effective_date_range,
                        units.strip(),
                        description.strip(),
                        len(records),
                        is_demonstration,
                    ),
                )
                ds_row = cur.fetchone()
                dataset_id = ds_row[0]

                cur.executemany(
                    """
                    INSERT INTO dataset_records (
                        dataset_id, psgc_code, location_name, indicator_name, year, value, unit
                    ) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            dataset_id,
                            r.psgc_code,
                            r.location_name,
                            r.indicator_name,
                            r.year,
                            r.value,
                            r.unit or units.strip(),
                        )
                        for r in records
                    ],
                )
            conn.commit()
    except psycopg.errors.UniqueViolation as exc:
        raise GeoPredictException(
            message=f"A dataset named '{name.strip()}' already exists.",
            code="DUPLICATE_DATASET_NAME",
            status_code=409,
        ) from exc

    return _row_to_dataset_item(ds_row)


def delete_dataset(settings: Settings, dataset_id: str) -> None:
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM datasets WHERE id::text = %s RETURNING id",
                (dataset_id,),
            )
            deleted = cur.fetchone()
            if not deleted:
                raise GeoPredictException("Dataset not found.", "DATASET_NOT_FOUND", 404)
        conn.commit()
