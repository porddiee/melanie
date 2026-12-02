from typing import List

import pandas as pd
import psycopg

from app.config import Settings
from models.ml_forecaster import train_and_forecast
from schemas.analysis import AnalysisDataSource, HistoricalPoint
from schemas.geo import GeoLocationItem
from schemas.prediction import (
    PredictedPoint,
    PredictionHistoryItem,
    PredictionMetrics,
    PredictionOptionsResponse,
    PredictionRequest,
    PredictionResponse,
)
from services.analysis_service import get_analysis_options
from utils.exceptions import GeoPredictException
from utils.psgc import PSGC_COUNTRY_CODE, normalize_psgc_code


def get_prediction_options(settings: Settings, category: str) -> PredictionOptionsResponse:
    """Return available indicators and historical year bounds for prediction."""
    opts = get_analysis_options(settings=settings, category=category)
    return PredictionOptionsResponse(
        category=opts.category,
        indicators=opts.indicators,
        min_year=opts.min_year,
        max_year=opts.max_year,
    )


def _format_value(val: float) -> str:
    if abs(val) >= 1000:
        return f"{val:,.0f}"
    return f"{val:.2f}".rstrip("0").rstrip(".")


def run_regional_prediction(
    settings: Settings,
    payload: PredictionRequest,
) -> PredictionResponse:
    """Validate historical data, train Scikit-learn forecaster, save metadata, and return estimates."""
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    norm_code = normalize_psgc_code(payload.psgc_code)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            # 1. Fetch location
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

            # 2. Determine target indicator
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
            indicators = [r[0] for r in cur.fetchall()]
            target_indicator = payload.indicator_name
            if not target_indicator or target_indicator not in indicators:
                target_indicator = indicators[0] if indicators else ""

            if not target_indicator:
                return PredictionResponse(
                    can_predict=False,
                    location=location,
                    category=payload.category,
                    indicator_name="",
                    unit="",
                    horizon_years=payload.horizon_years,
                    historical_series=[],
                    predicted_series=[],
                    model_name="Not Trained (No Data)",
                    metrics=None,
                    summary=f"No historical datasets are available for '{payload.category}'. Import a validated multi-year CSV dataset first.",
                    limitations=[
                        "At least 3 chronological observation years are required to train a regression model."
                    ],
                    data_sources=[],
                )

            # 3. Query historical records
            cur.execute(
                """
                SELECT dr.year, dr.value, dr.unit,
                       d.name, d.source, d.source_url, d.date_range, d.is_demonstration
                FROM dataset_records dr
                JOIN datasets d ON d.id = dr.dataset_id
                WHERE dr.psgc_code = %s
                  AND d.category = %s
                  AND dr.indicator_name = %s
                  AND d.status = 'active'
                ORDER BY dr.year ASC
                """,
                (norm_code, payload.category, target_indicator),
            )
            rows = cur.fetchall()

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
                    GROUP BY dr.year
                    ORDER BY dr.year ASC
                    """,
                    (payload.category, target_indicator),
                )
                rows = cur.fetchall()

            if not rows:
                return PredictionResponse(
                    can_predict=False,
                    location=location,
                    category=payload.category,
                    indicator_name=target_indicator,
                    unit="",
                    horizon_years=payload.horizon_years,
                    historical_series=[],
                    predicted_series=[],
                    model_name="Not Trained (No Data)",
                    metrics=None,
                    summary=f"No historical records exist for {location.name} ({location.psgc_code}) under '{target_indicator}'.",
                    limitations=[
                        "Historical data for the selected location is required before generating an estimate."
                    ],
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
            df = df.drop_duplicates(subset=["year"], keep="last").sort_values("year")

            unit = str(df.iloc[-1]["unit"] or "")
            historical_series = [
                HistoricalPoint(
                    year=int(r["year"]),
                    value=float(r["value"]),
                    unit=str(r["unit"] or unit),
                )
                for _, r in df.iterrows()
            ]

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

            # Enforce minimum observations (Climate requires >= 4 points for trend extrapolation)
            min_required = 4 if payload.category == "Climate and Environment" else 3
            if len(df) < min_required:
                reason = (
                    f"Climate trend extrapolation requires at least {min_required} chronological observation years; "
                    f"only {len(df)} year(s) are currently available for {location.name}. "
                    "Statistical trend extrapolation is not equivalent to a scientifically validated climate model, "
                    "so prediction is disabled until a longer PAGASA multi-year climate dataset is uploaded."
                    if payload.category == "Climate and Environment"
                    else f"Prediction requires at least {min_required} chronological observations; only {len(df)} found."
                )
                return PredictionResponse(
                    can_predict=False,
                    location=location,
                    category=payload.category,
                    indicator_name=target_indicator,
                    unit=unit,
                    horizon_years=payload.horizon_years,
                    historical_series=historical_series,
                    predicted_series=[],
                    model_name="Disabled (Insufficient Historical Data)",
                    metrics=None,
                    summary=reason,
                    limitations=[reason],
                    data_sources=data_sources,
                )

            # 4. Train & forecast with Scikit-learn
            years_list = [int(y) for y in df["year"].tolist()]
            values_list = [float(v) for v in df["value"].tolist()]
            is_pct = unit.strip() == "%" or "share" in target_indicator.lower()

            forecast = train_and_forecast(
                years=years_list,
                values=values_list,
                horizon_years=payload.horizon_years,
                min_non_negative=True,
                max_pct_bound=100.0 if is_pct else None,
            )

            predicted_series = [
                PredictedPoint(
                    year=p.year,
                    predicted_value=p.predicted_value,
                    estimated_growth_pct=p.estimated_growth_pct,
                    unit=unit,
                    is_estimate=True,
                )
                for p in forecast.predictions
            ]

            metrics = PredictionMetrics(
                mae=forecast.mae,
                rmse=forecast.rmse,
                r2=forecast.r2,
                validation_method=forecast.validation_method,
                training_points=forecast.training_points,
            )

            last_actual_yr = years_list[-1]
            last_actual_val = values_list[-1]
            final_est = predicted_series[-1]
            unit_suffix = f" {unit}" if unit else ""
            growth_str = (
                f" ({final_est.estimated_growth_pct:+.2f}% relative to {last_actual_yr})"
                if final_est.estimated_growth_pct is not None
                else ""
            )

            summary = (
                f"Based on {forecast.training_points} historical observations "
                f"({years_list[0]}–{last_actual_yr}), {forecast.model_name} estimates that "
                f"{target_indicator} in {location.name} could reach approximately "
                f"{_format_value(final_est.predicted_value)}{unit_suffix} by {final_est.year}"
                f"{growth_str}. All future values are statistical estimates, not guaranteed outcomes."
            )

            limitations: List[str] = [
                "Future values are statistical estimates derived from historical trends and are not guaranteed.",
                "Unforeseen policy, economic, migration, or environmental events are not captured by univariate historical regression.",
            ]
            historical_span = years_list[-1] - years_list[0]
            if payload.horizon_years > max(historical_span, 3):
                limitations.append(
                    f"Extrapolation warning: forecasting {payload.horizon_years} years ahead from {forecast.training_points} historical points ({years_list[0]}–{last_actual_yr}) increases uncertainty."
                )
            if payload.category == "Urban and Regional Development":
                limitations.append(
                    "Urbanization share estimates reflect demographic trends and do not predict physical urban land expansion."
                )
            if payload.category == "Climate and Environment":
                limitations.append(
                    "This output represents historical trend extrapolation only, not a scientifically validated physical climate model."
                )
            if any(s.is_demonstration for s in data_sources):
                limitations.append(
                    "Underlying dataset is marked as a Demonstration dataset. Upload official PSA/PAGASA CSVs for production research."
                )

            # 5. Persist prediction_records + model_metadata
            cur.execute(
                """
                INSERT INTO prediction_records (
                    title, region_psgc_code, province_psgc_code,
                    location_name, horizon_years, model_name, status
                ) VALUES (%s, %s, %s, %s, %s, %s, 'completed')
                RETURNING id::text
                """,
                (
                    f"{payload.category}: {target_indicator} ({payload.horizon_years}y)",
                    location.region_psgc_code,
                    location.province_psgc_code,
                    location.name,
                    payload.horizon_years,
                    forecast.model_name,
                ),
            )
            prediction_id = cur.fetchone()[0]

            cur.execute(
                """
                INSERT INTO model_metadata (
                    prediction_id, psgc_code, category, indicator_name,
                    model_name, validation_method, training_points,
                    horizon_years, mae, rmse, r2
                ) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    prediction_id,
                    location.psgc_code,
                    payload.category,
                    target_indicator,
                    forecast.model_name,
                    forecast.validation_method,
                    forecast.training_points,
                    payload.horizon_years,
                    forecast.mae,
                    forecast.rmse,
                    forecast.r2,
                ),
            )
        conn.commit()

    return PredictionResponse(
        can_predict=True,
        location=location,
        category=payload.category,
        indicator_name=target_indicator,
        unit=unit,
        horizon_years=payload.horizon_years,
        historical_series=historical_series,
        predicted_series=predicted_series,
        model_name=forecast.model_name,
        metrics=metrics,
        summary=summary,
        limitations=limitations,
        data_sources=data_sources,
    )


def get_prediction_history(settings: Settings, limit: int = 20) -> List[PredictionHistoryItem]:
    """Return recent prediction runs joined with model evaluation metrics."""
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT pr.id::text, pr.title, pr.region_psgc_code, pr.location_name,
                       pr.horizon_years, pr.model_name, pr.status,
                       mm.mae, mm.rmse, mm.r2, pr.created_at
                FROM prediction_records pr
                LEFT JOIN model_metadata mm ON mm.prediction_id = pr.id
                ORDER BY pr.created_at DESC
                LIMIT %s
                """,
                (limit,),
            )
            rows = cur.fetchall()

    return [
        PredictionHistoryItem(
            id=r[0],
            title=r[1],
            region_psgc_code=r[2],
            location_name=r[3],
            horizon_years=int(r[4]),
            model_name=r[5],
            status=r[6],
            mae=float(r[7]) if r[7] is not None else None,
            rmse=float(r[8]) if r[8] is not None else None,
            r2=float(r[9]) if r[9] is not None else None,
            created_at=r[10],
        )
        for r in rows
    ]
