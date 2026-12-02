from typing import List, Optional

import numpy as np
import pandas as pd
import psycopg

from app.config import Settings
from schemas.analysis import (
    AnalysisDataSource,
    AnalysisHistoryItem,
    AnalysisOptionsResponse,
    AnalysisRequest,
    AnalysisResponse,
    AnalysisStatItem,
    HistoricalPoint,
    RegionalComparisonItem,
)
from schemas.geo import GeoLocationItem
from utils.exceptions import GeoPredictException
from utils.psgc import PSGC_COUNTRY_CODE, normalize_psgc_code


def get_analysis_options(settings: Settings, category: str) -> AnalysisOptionsResponse:
    """Return available indicators and min/max years for a dataset category."""
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT dr.indicator_name
                FROM dataset_records dr
                JOIN datasets d ON d.id = dr.dataset_id
                WHERE d.category = %s AND d.status = 'active'
                ORDER BY dr.indicator_name ASC
                """,
                (category,),
            )
            indicators = [r[0] for r in cur.fetchall()]

            cur.execute(
                """
                SELECT MIN(dr.year), MAX(dr.year)
                FROM dataset_records dr
                JOIN datasets d ON d.id = dr.dataset_id
                WHERE d.category = %s AND d.status = 'active'
                """,
                (category,),
            )
            yr_row = cur.fetchone()

    return AnalysisOptionsResponse(
        category=category,
        indicators=indicators,
        min_year=int(yr_row[0]) if yr_row and yr_row[0] is not None else None,
        max_year=int(yr_row[1]) if yr_row and yr_row[1] is not None else None,
    )


def _format_number(val: float) -> str:
    if abs(val) >= 1000:
        return f"{val:,.1f}" if not val.is_integer() else f"{int(val):,}"
    return f"{val:.2f}".rstrip("0").rstrip(".")


def _build_factual_summary(
    location_name: str,
    category: str,
    indicator_name: str,
    unit: str,
    df: pd.DataFrame,
) -> str:
    first_row = df.iloc[0]
    last_row = df.iloc[-1]
    start_yr = int(first_row["year"])
    end_yr = int(last_row["year"])
    start_val = float(first_row["value"])
    end_val = float(last_row["value"])
    unit_suffix = f" {unit}" if unit else ""

    if len(df) == 1 or start_yr == end_yr:
        return (
            f"{location_name} recorded {indicator_name} of "
            f"{_format_number(end_val)}{unit_suffix} in {end_yr}."
        )

    diff = end_val - start_val
    direction = "an increasing" if diff > 0 else "a decreasing" if diff < 0 else "a stable"
    pct_str = ""
    if start_val != 0:
        pct = (diff / abs(start_val)) * 100.0
        pct_str = f" ({pct:+.2f}%)"

    caveat = ""
    if category == "Urban and Regional Development" and "population" in indicator_name.lower():
        caveat = " Note: population metrics reflect demographic concentration and do not independently measure physical urban land expansion."

    return (
        f"{location_name} recorded {indicator_name} moving from "
        f"{_format_number(start_val)}{unit_suffix} ({start_yr}) to "
        f"{_format_number(end_val)}{unit_suffix} ({end_yr}){pct_str}. "
        f"The observed dataset indicates {direction} trend across {start_yr}–{end_yr}.{caveat}"
    )


def run_geographic_analysis(
    settings: Settings,
    payload: AnalysisRequest,
) -> AnalysisResponse:
    """Compute historical trends, statistics, comparisons, and summary from real DB records."""
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    norm_code = normalize_psgc_code(payload.psgc_code)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            # 1. Fetch target PSGC location
            cur.execute(
                """
                SELECT psgc_code, name, geo_level, parent_psgc_code,
                       region_psgc_code, province_psgc_code, area_km2, has_boundary
                FROM psgc_locations
                WHERE psgc_code = %s
                """,
                (norm_code,),
            )
            loc_row = cur.fetchone()
            if not loc_row:
                raise GeoPredictException(
                    message=f"PSGC code '{norm_code}' was not found.",
                    code="LOCATION_NOT_FOUND",
                    status_code=404,
                )

            location = GeoLocationItem(
                psgc_code=loc_row[0],
                name=loc_row[1],
                geo_level=loc_row[2],
                parent_psgc_code=loc_row[3],
                region_psgc_code=loc_row[4],
                province_psgc_code=loc_row[5],
                area_km2=float(loc_row[6]) if loc_row[6] is not None else None,
                has_boundary=bool(loc_row[7]),
            )

            # 2. Available indicators in category
            cur.execute(
                """
                SELECT DISTINCT dr.indicator_name
                FROM dataset_records dr
                JOIN datasets d ON d.id = dr.dataset_id
                WHERE d.category = %s AND d.status = 'active'
                ORDER BY dr.indicator_name ASC
                """,
                (payload.category,),
            )
            available_indicators = [r[0] for r in cur.fetchall()]

            target_indicator = payload.indicator_name
            if not target_indicator or target_indicator not in available_indicators:
                target_indicator = available_indicators[0] if available_indicators else ""

            if not target_indicator:
                return AnalysisResponse(
                    has_data=False,
                    location=location,
                    category=payload.category,
                    indicator_name="",
                    unit="",
                    start_year=payload.start_year,
                    end_year=payload.end_year,
                    available_indicators=[],
                    stats=[],
                    historical_series=[],
                    regional_comparisons=[],
                    summary=f"No datasets have been imported yet for '{payload.category}'. Upload a validated CSV on the Datasets page to run analysis.",
                    data_sources=[],
                )

            # 3. Query historical records for target location (or aggregate child regions if Country 0000000000 has no direct rows)
            year_clauses = ""
            year_params: List[object] = []
            if payload.start_year is not None:
                year_clauses += " AND dr.year >= %s"
                year_params.append(payload.start_year)
            if payload.end_year is not None:
                year_clauses += " AND dr.year <= %s"
                year_params.append(payload.end_year)

            cur.execute(
                f"""
                SELECT dr.year, dr.value, dr.unit,
                       d.name, d.source, d.source_url, d.date_range, d.is_demonstration
                FROM dataset_records dr
                JOIN datasets d ON d.id = dr.dataset_id
                WHERE dr.psgc_code = %s
                  AND d.category = %s
                  AND dr.indicator_name = %s
                  AND d.status = 'active'
                  {year_clauses}
                ORDER BY dr.year ASC
                """,
                [norm_code, payload.category, target_indicator, *year_params],
            )
            rows = cur.fetchall()

            # If Country (0000000000) has no direct rows, aggregate across all 18 regions
            if not rows and norm_code == PSGC_COUNTRY_CODE:
                agg_fn = "SUM" if "population" in target_indicator.lower() and "share" not in target_indicator.lower() else "AVG"
                cur.execute(
                    f"""
                    SELECT dr.year, {agg_fn}(dr.value) AS value, MAX(dr.unit) AS unit,
                           MAX(d.name), MAX(d.source), MAX(d.source_url), MAX(d.date_range),
                           BOOL_OR(d.is_demonstration)
                    FROM dataset_records dr
                    JOIN datasets d ON d.id = dr.dataset_id
                    JOIN psgc_locations p ON p.psgc_code = dr.psgc_code
                    WHERE p.geo_level = 'Reg'
                      AND d.category = %s
                      AND dr.indicator_name = %s
                      AND d.status = 'active'
                      {year_clauses}
                    GROUP BY dr.year
                    ORDER BY dr.year ASC
                    """,
                    [payload.category, target_indicator, *year_params],
                )
                rows = cur.fetchall()

            if not rows:
                return AnalysisResponse(
                    has_data=False,
                    location=location,
                    category=payload.category,
                    indicator_name=target_indicator,
                    unit="",
                    start_year=payload.start_year,
                    end_year=payload.end_year,
                    available_indicators=available_indicators,
                    stats=[],
                    historical_series=[],
                    regional_comparisons=[],
                    summary=f"No records found for {location.name} ({location.psgc_code}) under '{target_indicator}' for the selected date range.",
                    data_sources=[],
                )

            df = pd.DataFrame(
                rows,
                columns=[
                    "year",
                    "value",
                    "unit",
                    "ds_name",
                    "ds_source",
                    "ds_url",
                    "ds_range",
                    "ds_demo",
                ],
            )
            # Deduplicate by year if multiple datasets cover the same year, keeping latest
            df = df.drop_duplicates(subset=["year"], keep="last").sort_values("year")

            unit = str(df.iloc[-1]["unit"] or "")
            latest_year = int(df.iloc[-1]["year"])
            latest_val = float(df.iloc[-1]["value"])
            first_val = float(df.iloc[0]["value"])
            first_year = int(df.iloc[0]["year"])

            stats: List[AnalysisStatItem] = [
                AnalysisStatItem(
                    label=f"Latest ({latest_year})",
                    value=_format_number(latest_val),
                    unit=unit,
                )
            ]

            if len(df) > 1 and first_val != 0:
                pct_change = ((latest_val - first_val) / abs(first_val)) * 100.0
                stats.append(
                    AnalysisStatItem(
                        label=f"Change ({first_year}–{latest_year})",
                        value=f"{pct_change:+.2f}%",
                        note="Period change",
                    )
                )

            mean_val = float(np.mean(df["value"].to_numpy(dtype=float)))
            stats.append(
                AnalysisStatItem(
                    label="Period Mean",
                    value=_format_number(mean_val),
                    unit=unit,
                )
            )

            if (
                payload.category == "Population and Demographics"
                and "population" in target_indicator.lower()
                and "density" not in target_indicator.lower()
                and "growth" not in target_indicator.lower()
                and location.area_km2
                and location.area_km2 > 0
            ):
                density = latest_val / location.area_km2
                stats.append(
                    AnalysisStatItem(
                        label="Population Density",
                        value=_format_number(density),
                        unit="persons/km²",
                        note=f"Area: {location.area_km2:,.1f} km²",
                    )
                )

            historical_series = [
                HistoricalPoint(
                    year=int(r["year"]),
                    value=float(r["value"]),
                    unit=str(r["unit"] or unit),
                )
                for _, r in df.iterrows()
            ]

            # 4. Regional comparison for latest_year across peer locations
            peer_level = "Reg" if location.geo_level in {"Country", "Reg"} else "Prov"
            peer_filter = ""
            peer_params: List[object] = [payload.category, target_indicator, latest_year, peer_level]
            if peer_level == "Prov" and location.region_psgc_code:
                peer_filter = " AND p.region_psgc_code = %s"
                peer_params.append(location.region_psgc_code)

            cur.execute(
                f"""
                SELECT DISTINCT ON (dr.psgc_code)
                       dr.psgc_code, dr.location_name, dr.value, dr.unit
                FROM dataset_records dr
                JOIN datasets d ON d.id = dr.dataset_id
                JOIN psgc_locations p ON p.psgc_code = dr.psgc_code
                WHERE d.category = %s
                  AND dr.indicator_name = %s
                  AND dr.year = %s
                  AND p.geo_level = %s
                  AND d.status = 'active'
                  {peer_filter}
                ORDER BY dr.psgc_code, dr.value DESC
                """,
                peer_params,
            )
            comp_rows = cur.fetchall()
            regional_comparisons = sorted(
                [
                    RegionalComparisonItem(
                        psgc_code=r[0],
                        location_name=r[1],
                        value=float(r[2]),
                        unit=str(r[3] or unit),
                        is_selected=(r[0] == norm_code),
                    )
                    for r in comp_rows
                ],
                key=lambda x: x.value,
                reverse=True,
            )

            # 5. Provenance sources
            seen_sources = set()
            data_sources: List[AnalysisDataSource] = []
            for _, r in df.iterrows():
                key = (r["ds_name"], r["ds_source"])
                if key not in seen_sources:
                    seen_sources.add(key)
                    data_sources.append(
                        AnalysisDataSource(
                            name=str(r["ds_name"]),
                            source=str(r["ds_source"]),
                            source_url=str(r["ds_url"] or ""),
                            date_range=str(r["ds_range"] or ""),
                            is_demonstration=bool(r["ds_demo"]),
                        )
                    )

            summary = _build_factual_summary(
                location_name=location.name,
                category=payload.category,
                indicator_name=target_indicator,
                unit=unit,
                df=df,
            )

            # 6. Record completed analysis in PostgreSQL
            cur.execute(
                """
                INSERT INTO analysis_records (
                    title, region_psgc_code, province_psgc_code,
                    location_name, indicator, status
                ) VALUES (%s, %s, %s, %s, %s, 'completed')
                """,
                (
                    f"{payload.category}: {target_indicator}",
                    location.region_psgc_code,
                    location.province_psgc_code,
                    location.name,
                    target_indicator,
                ),
            )
        conn.commit()

    return AnalysisResponse(
        has_data=True,
        location=location,
        category=payload.category,
        indicator_name=target_indicator,
        unit=unit,
        start_year=first_year,
        end_year=latest_year,
        available_indicators=available_indicators,
        stats=stats,
        historical_series=historical_series,
        regional_comparisons=regional_comparisons,
        summary=summary,
        data_sources=data_sources,
    )


def get_analysis_history(settings: Settings, limit: int = 20) -> List[AnalysisHistoryItem]:
    """Return recent completed analysis records from PostgreSQL."""
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id::text, title, region_psgc_code, province_psgc_code,
                       location_name, indicator, status, created_at
                FROM analysis_records
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (limit,),
            )
            rows = cur.fetchall()

    return [
        AnalysisHistoryItem(
            id=r[0],
            title=r[1],
            region_psgc_code=r[2],
            province_psgc_code=r[3],
            location_name=r[4],
            indicator=r[5],
            status=r[6],
            created_at=r[7],
        )
        for r in rows
    ]
