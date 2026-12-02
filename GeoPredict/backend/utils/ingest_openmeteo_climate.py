"""Ingest 2015-2025 historical Annual Rainfall and Mean Temperature for all 18 Philippine regions via Open-Meteo ERA5."""

from collections import defaultdict
from pathlib import Path
import sys
from typing import Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
import psycopg

from app.config import get_settings
from services.geo_service import get_all_regions
from utils.ingest_psa_edu_agri import _upsert_dataset_and_records

REGION_COORDS: Dict[str, Tuple[float, float]] = {
    "0100000000": (16.0832, 120.6200),
    "0200000000": (17.6132, 121.7270),
    "0300000000": (15.4828, 120.7120),
    "0400000000": (14.1008, 121.0794),
    "0500000000": (13.4210, 123.4137),
    "0600000000": (11.0050, 122.5373),
    "0700000000": (10.3157, 123.8854),
    "0800000000": (11.2445, 125.0038),
    "0900000000": (7.8327, 123.4357),
    "1000000000": (8.4542, 124.6319),
    "1100000000": (7.1907, 125.4553),
    "1200000000": (6.2707, 124.6857),
    "1300000000": (14.5995, 120.9842),
    "1400000000": (17.3513, 121.1719),
    "1600000000": (8.9475, 125.5406),
    "1700000000": (12.8797, 121.4000),
    "1800000000": (10.0000, 123.0000),
    "1900000000": (7.2047, 124.2310),
}

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def ingest_openmeteo_climate() -> int:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    regions = get_all_regions()
    records: List[Tuple[str, str, str, int, float, str]] = []

    with httpx.Client(timeout=60) as client:
        lat_param = ",".join(str(REGION_COORDS[reg.psgc_code][0]) for reg in regions)
        lon_param = ",".join(str(REGION_COORDS[reg.psgc_code][1]) for reg in regions)
        resp = client.get(
            ARCHIVE_URL,
            params={
                "latitude": lat_param,
                "longitude": lon_param,
                "start_date": "2015-01-01",
                "end_date": "2025-12-31",
                "daily": "temperature_2m_mean,precipitation_sum",
                "timezone": "Asia/Manila",
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        results = payload if isinstance(payload, list) else [payload]

        for reg, reg_data in zip(regions, results):
            daily = reg_data["daily"]

            rain_by_year: Dict[int, float] = defaultdict(float)
            temp_by_year: Dict[int, List[float]] = defaultdict(list)

            for dt, temp, rain in zip(
                daily["time"], daily["temperature_2m_mean"], daily["precipitation_sum"]
            ):
                yr = int(dt[:4])
                if rain is not None:
                    rain_by_year[yr] += float(rain)
                if temp is not None:
                    temp_by_year[yr].append(float(temp))

            for yr in sorted(rain_by_year.keys()):
                records.append(
                    (
                        reg.psgc_code,
                        reg.name,
                        "Annual Rainfall",
                        yr,
                        round(rain_by_year[yr], 1),
                        "mm",
                    )
                )
            for yr in sorted(temp_by_year.keys()):
                vals = temp_by_year[yr]
                if vals:
                    records.append(
                        (
                            reg.psgc_code,
                            reg.name,
                            "Mean Temperature",
                            yr,
                            round(sum(vals) / len(vals), 2),
                            "°C",
                        )
                    )

    with psycopg.connect(settings.database_url, connect_timeout=20) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE datasets
                SET status = 'archived', updated_at = NOW()
                WHERE name = 'Philippine Regional Climate Indicators (Demo)'
                """
            )
        _upsert_dataset_and_records(
            conn,
            name="Philippine Regional Climate Reanalysis (Open-Meteo ERA5, 2015-2025)",
            category="Climate and Environment",
            source="Open-Meteo ERA5 Historical Weather Archive",
            source_url="https://open-meteo.com/en/docs/historical-weather-api",
            coverage="Philippines (18 Administrative Regions)",
            date_range="2015-2025",
            units="mm / °C",
            description="11-year historical annual rainfall (mm) and mean temperature (°C) aggregated from daily ERA5 reanalysis at regional reference coordinates.",
            records=records,
        )
        conn.commit()

    return len(records)


if __name__ == "__main__":
    cnt = ingest_openmeteo_climate()
    print(f"Ingested Open-Meteo ERA5 climate dataset: {cnt} records")
