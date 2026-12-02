import logging
from typing import List, Optional

import psycopg

from app.config import Settings
from schemas.dashboard import (
    ChoroplethRegionItem,
    ChoroplethResponse,
    DashboardStats,
    DashboardSummaryResponse,
    RecentActivityItem,
    RegionalOverview,
)
from utils.exceptions import GeoPredictException
from utils.psgc import PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME, normalize_psgc_code

logger = logging.getLogger(__name__)


def get_dashboard_summary(
    settings: Settings,
    region_code: Optional[str] = None,
) -> DashboardSummaryResponse:
    """Query Supabase PostgreSQL for real dashboard statistics, regional overview, and recent activities."""
    if not settings.database_url:
        raise GeoPredictException(
            message="Database connection is not configured.",
            code="DATABASE_NOT_CONFIGURED",
            status_code=503,
        )

    norm_region = normalize_psgc_code(region_code) if region_code else ""

    try:
        with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                # 1. Core statistics from actual database tables
                cur.execute(
                    """
                    SELECT
                        (SELECT COUNT(*) FROM psgc_locations WHERE geo_level = 'Reg') AS total_regions,
                        (SELECT COUNT(*) FROM psgc_locations WHERE geo_level = 'Prov') AS total_provinces,
                        (SELECT COUNT(*) FROM datasets WHERE status = 'active') AS available_datasets,
                        (SELECT COUNT(*) FROM analysis_records WHERE status = 'completed') AS completed_analyses
                    """
                )
                row = cur.fetchone()
                stats = DashboardStats(
                    total_regions=int(row[0]),
                    total_provinces=int(row[1]),
                    available_datasets=int(row[2]),
                    completed_analyses=int(row[3]),
                )

                # 2. Regional overview backed by psgc_locations
                if norm_region:
                    cur.execute(
                        """
                        SELECT psgc_code, name, geo_level, area_km2
                        FROM psgc_locations
                        WHERE psgc_code = %s AND geo_level = 'Reg'
                        """,
                        (norm_region,),
                    )
                    reg_row = cur.fetchone()
                    if not reg_row:
                        raise GeoPredictException(
                            message=f"Region PSGC code '{norm_region}' was not found.",
                            code="REGION_NOT_FOUND",
                            status_code=404,
                        )
                    cur.execute(
                        """
                        SELECT
                            COUNT(*) FILTER (WHERE geo_level IN ('Prov', 'Dist', 'SGU')) AS prov_count,
                            COUNT(*) FILTER (WHERE geo_level IN ('City', 'Mun', 'SubMun')) AS muni_count
                        FROM psgc_locations
                        WHERE region_psgc_code = %s
                        """,
                        (norm_region,),
                    )
                    counts_row = cur.fetchone()

                    # Query real population series if available in dataset_records
                    cur.execute(
                        """
                        SELECT dr.year, dr.value
                        FROM dataset_records dr
                        JOIN datasets d ON d.id = dr.dataset_id
                        WHERE dr.psgc_code = %s
                          AND d.category = 'Population and Demographics'
                          AND LOWER(dr.indicator_name) = 'population'
                          AND d.status = 'active'
                        ORDER BY dr.year DESC
                        LIMIT 2
                        """,
                        (norm_region,),
                    )
                    pop_rows = cur.fetchall()
                    area_val = float(reg_row[3]) if reg_row[3] is not None else None
                    pop_latest = int(round(pop_rows[0][1])) if pop_rows else None
                    pop_growth = None
                    if len(pop_rows) >= 2 and pop_rows[1][1] > 0:
                        pop_growth = round(
                            ((pop_rows[0][1] - pop_rows[1][1]) / pop_rows[1][1]) * 100.0,
                            2,
                        )
                    pop_density = (
                        round(pop_latest / area_val, 1)
                        if pop_latest is not None and area_val and area_val > 0
                        else None
                    )

                    regional_overview = RegionalOverview(
                        psgc_code=reg_row[0],
                        name=reg_row[1],
                        geo_level=reg_row[2],
                        area_km2=area_val,
                        province_count=int(counts_row[0]),
                        municipality_count=int(counts_row[1]),
                        population=pop_latest,
                        population_growth=pop_growth,
                        population_density=pop_density,
                        has_population_data=pop_latest is not None,
                    )
                else:
                    cur.execute(
                        """
                        SELECT
                            COALESCE(SUM(area_km2) FILTER (WHERE geo_level = 'Reg'), 0) AS total_area,
                            COUNT(*) FILTER (WHERE geo_level = 'Prov') AS prov_count,
                            COUNT(*) FILTER (WHERE geo_level IN ('City', 'Mun', 'SubMun')) AS muni_count
                        FROM psgc_locations
                        """
                    )
                    nat_row = cur.fetchone()
                    cur.execute(
                        """
                        SELECT dr.year, dr.value
                        FROM dataset_records dr
                        JOIN datasets d ON d.id = dr.dataset_id
                        WHERE dr.psgc_code = %s
                          AND d.category = 'Population and Demographics'
                          AND LOWER(dr.indicator_name) = 'population'
                          AND d.status = 'active'
                        ORDER BY dr.year DESC
                        LIMIT 2
                        """,
                        (PSGC_COUNTRY_CODE,),
                    )
                    nat_pop_rows = cur.fetchall()
                    nat_area = float(nat_row[0]) if nat_row[0] is not None else None
                    nat_pop = int(round(nat_pop_rows[0][1])) if nat_pop_rows else None
                    nat_growth = None
                    if len(nat_pop_rows) >= 2 and nat_pop_rows[1][1] > 0:
                        nat_growth = round(
                            ((nat_pop_rows[0][1] - nat_pop_rows[1][1]) / nat_pop_rows[1][1]) * 100.0,
                            2,
                        )
                    nat_density = (
                        round(nat_pop / nat_area, 1)
                        if nat_pop is not None and nat_area and nat_area > 0
                        else None
                    )
                    regional_overview = RegionalOverview(
                        psgc_code=PSGC_COUNTRY_CODE,
                        name=PSGC_COUNTRY_NAME,
                        geo_level="Country",
                        area_km2=nat_area,
                        province_count=int(nat_row[1]),
                        municipality_count=int(nat_row[2]),
                        population=nat_pop,
                        population_growth=nat_growth,
                        population_density=nat_density,
                        has_population_data=nat_pop is not None,
                    )

                # 3. Recent analysis and prediction activities
                cur.execute(
                    """
                    SELECT id::text, 'analysis' AS activity_type, title, location_name,
                           region_psgc_code, status, created_at
                    FROM analysis_records
                    UNION ALL
                    SELECT id::text, 'prediction' AS activity_type, title, location_name,
                           region_psgc_code, status, created_at
                    FROM prediction_records
                    ORDER BY created_at DESC
                    LIMIT 10
                    """
                )
                activity_rows = cur.fetchall()
                recent_activities: List[RecentActivityItem] = [
                    RecentActivityItem(
                        id=r[0],
                        activity_type=r[1],
                        title=r[2],
                        location_name=r[3],
                        region_psgc_code=r[4],
                        status=r[5],
                        created_at=r[6],
                    )
                    for r in activity_rows
                ]

        return DashboardSummaryResponse(
            stats=stats,
            regional_overview=regional_overview,
            recent_activities=recent_activities,
            database_connected=True,
        )
    except GeoPredictException:
        raise
    except psycopg.Error as exc:
        logger.exception("Database query failed while building dashboard summary: %s", exc)
        raise GeoPredictException(
            message="Failed to query dashboard data from PostgreSQL.",
            code="DATABASE_QUERY_ERROR",
            status_code=503,
            details={"reason": str(exc).splitlines()[0][:200]},
        ) from exc


def get_dashboard_choropleth(
    settings: Settings,
    metric: str = "population",
) -> ChoroplethResponse:
    """Return regional values for map choropleth shading and Top 5 ranking."""
    if not settings.database_url:
        raise GeoPredictException("Database is not configured.", "DATABASE_NOT_CONFIGURED", 503)

    if metric not in {"population", "density", "palay"}:
        metric = "population"

    try:
        with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                if metric in {"population", "density"}:
                    cur.execute(
                        """
                        SELECT MAX(dr.year)
                        FROM dataset_records dr
                        JOIN datasets d ON d.id = dr.dataset_id
                        JOIN psgc_locations p ON p.psgc_code = dr.psgc_code
                        WHERE p.geo_level = 'Reg'
                          AND d.category = 'Population and Demographics'
                          AND LOWER(dr.indicator_name) = 'population'
                          AND d.status = 'active'
                        """
                    )
                    latest_yr = int(cur.fetchone()[0] or 2024)
                    cur.execute(
                        """
                        WITH ranked AS (
                            SELECT dr.psgc_code, p.name, p.area_km2, dr.year, dr.value,
                                   LAG(dr.value) OVER (PARTITION BY dr.psgc_code ORDER BY dr.year ASC) AS prev_val
                            FROM dataset_records dr
                            JOIN datasets d ON d.id = dr.dataset_id
                            JOIN psgc_locations p ON p.psgc_code = dr.psgc_code
                            WHERE p.geo_level = 'Reg'
                              AND d.category = 'Population and Demographics'
                              AND LOWER(dr.indicator_name) = 'population'
                              AND d.status = 'active'
                        )
                        SELECT psgc_code, name, area_km2, value, prev_val
                        FROM ranked
                        WHERE year = %s
                        """,
                        (latest_yr,),
                    )
                    rows = cur.fetchall()
                    items: List[ChoroplethRegionItem] = []
                    for psgc_code, name, area_km2, val, prev_val in rows:
                        area = float(area_km2) if area_km2 is not None else None
                        growth = (
                            round(((val - prev_val) / prev_val) * 100.0, 2)
                            if prev_val and prev_val > 0
                            else None
                        )
                        if metric == "density":
                            if not area or area <= 0:
                                continue
                            num_val = round(float(val) / area, 1)
                            fmt = f"{num_val:,.1f} /km²"
                        else:
                            num_val = float(round(val))
                            fmt = f"{int(num_val):,}"

                        items.append(
                            ChoroplethRegionItem(
                                psgc_code=psgc_code,
                                name=name,
                                value=num_val,
                                formatted_value=fmt,
                                growth_pct=growth,
                                area_km2=area,
                            )
                        )
                    items.sort(key=lambda x: x.value, reverse=True)
                    return ChoroplethResponse(
                        metric=metric,
                        label="Population Density (2024)" if metric == "density" else "Population (2024 POPCEN)",
                        unit="persons/km²" if metric == "density" else "persons",
                        year=latest_yr,
                        items=items,
                    )

                cur.execute(
                    """
                    SELECT dr.year
                    FROM dataset_records dr
                    JOIN datasets d ON d.id = dr.dataset_id
                    JOIN psgc_locations p ON p.psgc_code = dr.psgc_code
                    WHERE p.geo_level = 'Reg'
                      AND d.category = 'Agriculture and Food Security'
                      AND dr.indicator_name = 'Palay Production'
                      AND d.status = 'active'
                    GROUP BY dr.year
                    HAVING COUNT(DISTINCT dr.psgc_code) >= 10
                    ORDER BY dr.year DESC
                    LIMIT 1
                    """
                )
                yr_row = cur.fetchone()
                latest_yr = int(yr_row[0]) if yr_row else 2025
                cur.execute(
                    """
                    SELECT DISTINCT ON (dr.psgc_code)
                           dr.psgc_code, p.name, p.area_km2, dr.value
                    FROM dataset_records dr
                    JOIN datasets d ON d.id = dr.dataset_id
                    JOIN psgc_locations p ON p.psgc_code = dr.psgc_code
                    WHERE p.geo_level = 'Reg'
                      AND d.category = 'Agriculture and Food Security'
                      AND dr.indicator_name = 'Palay Production'
                      AND dr.year = %s
                      AND d.status = 'active'
                    ORDER BY dr.psgc_code, dr.value DESC
                    """,
                    (latest_yr,),
                )
                items = [
                    ChoroplethRegionItem(
                        psgc_code=r[0],
                        name=r[1],
                        value=float(r[3]),
                        formatted_value=f"{float(r[3]):,.0f} MT",
                        area_km2=float(r[2]) if r[2] is not None else None,
                    )
                    for r in cur.fetchall()
                ]
                items.sort(key=lambda x: x.value, reverse=True)
                return ChoroplethResponse(
                    metric="palay",
                    label=f"Palay Production ({latest_yr})",
                    unit="metric tons",
                    year=latest_yr,
                    items=items,
                )
    except psycopg.Error as exc:
        logger.exception("Database query failed while building choropleth: %s", exc)
        raise GeoPredictException(
            message="Failed to query choropleth data from PostgreSQL.",
            code="DATABASE_QUERY_ERROR",
            status_code=503,
            details={"reason": str(exc).splitlines()[0][:200]},
        ) from exc
