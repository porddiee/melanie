"""Seed clearly-labeled demonstration datasets for all 3 GeoPredict analysis categories."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg

from app.config import get_settings
from services.geo_service import get_all_regions

# Illustrative regional baselines (marked is_demonstration=TRUE in database)
REGION_POP_2020 = {
    "0100000000": 5301139,
    "0200000000": 3685744,
    "0300000000": 12422172,
    "0400000000": 16195042,
    "0500000000": 6082165,
    "0600000000": 4730771,
    "0700000000": 6545603,
    "0800000000": 4547150,
    "0900000000": 3875576,
    "1000000000": 5022768,
    "1100000000": 5243536,
    "1200000000": 4360974,
    "1300000000": 13484462,
    "1400000000": 1797660,
    "1600000000": 2804788,
    "1700000000": 3228558,
    "1800000000": 4760849,
    "1900000000": 4944800,
}

REGION_URBAN_SHARE_2020 = {
    "1300000000": 100.0,
    "0400000000": 70.5,
    "0300000000": 66.2,
    "1100000000": 66.8,
    "0700000000": 54.3,
    "1000000000": 50.1,
    "1200000000": 48.2,
    "1800000000": 44.5,
    "0100000000": 41.0,
    "0600000000": 39.2,
    "1700000000": 36.4,
    "0900000000": 35.8,
    "1600000000": 34.7,
    "1400000000": 34.1,
    "0200000000": 28.9,
    "0500000000": 27.6,
    "0800000000": 24.5,
    "1900000000": 26.2,
}


def seed_analysis_datasets() -> None:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured in .env")

    regions = get_all_regions()

    datasets_spec = [
        (
            "Philippine Regional Population Series (Demo)",
            "Population and Demographics",
            "PSA Census Reference (Demonstration)",
            "https://psa.gov.ph",
            "National (18 Regions)",
            "2010-2020",
            "persons",
            "Demonstration regional population series across 2010, 2015, and 2020 for testing GeoPredict analysis.",
            True,
        ),
        (
            "Philippine Regional Urban Share Series (Demo)",
            "Urban and Regional Development",
            "PSA / Philippine Open Data (Demonstration)",
            "https://psa.gov.ph",
            "National (18 Regions)",
            "2015-2024",
            "%",
            "Demonstration regional urban population share series. Reflects demographic share, not physical land expansion.",
            True,
        ),
        (
            "Philippine Regional Climate Indicators (Demo)",
            "Climate and Environment",
            "PAGASA Climate Reference (Demonstration)",
            "https://bagong.pagasa.dost.gov.ph",
            "National (18 Regions)",
            "2020-2024",
            "mm / °C",
            "Demonstration regional annual rainfall (mm) and mean temperature (°C) series for testing climate analysis.",
            True,
        ),
    ]

    with psycopg.connect(settings.database_url, connect_timeout=15) as conn:
        with conn.cursor() as cur:
            ds_ids = {}
            for spec in datasets_spec:
                cur.execute(
                    """
                    INSERT INTO datasets (
                        name, category, source, source_url, coverage,
                        date_range, units, description, file_format,
                        record_count, is_demonstration, status, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'CSV', 0, %s, 'active', NOW())
                    ON CONFLICT (name) DO UPDATE SET
                        category = EXCLUDED.category,
                        source = EXCLUDED.source,
                        date_range = EXCLUDED.date_range,
                        units = EXCLUDED.units,
                        description = EXCLUDED.description,
                        is_demonstration = EXCLUDED.is_demonstration,
                        updated_at = NOW()
                    RETURNING id::text
                    """,
                    spec,
                )
                ds_ids[spec[1]] = cur.fetchone()[0]

            # 1. Population records
            pop_records = []
            pop_id = ds_ids["Population and Demographics"]
            for reg in regions:
                base_2020 = REGION_POP_2020.get(reg.psgc_code, 3500000)
                pop_records.extend(
                    [
                        (pop_id, reg.psgc_code, reg.name, "Population", 2010, round(base_2020 * 0.87), "persons"),
                        (pop_id, reg.psgc_code, reg.name, "Population", 2015, round(base_2020 * 0.94), "persons"),
                        (pop_id, reg.psgc_code, reg.name, "Population", 2020, base_2020, "persons"),
                    ]
                )

            # 2. Urban share records
            urb_records = []
            urb_id = ds_ids["Urban and Regional Development"]
            for reg in regions:
                base = REGION_URBAN_SHARE_2020.get(reg.psgc_code, 40.0)
                urb_records.extend(
                    [
                        (urb_id, reg.psgc_code, reg.name, "Urban Population Share", 2015, round(max(10.0, base - 2.4), 1), "%"),
                        (urb_id, reg.psgc_code, reg.name, "Urban Population Share", 2020, base, "%"),
                        (urb_id, reg.psgc_code, reg.name, "Urban Population Share", 2024, round(min(100.0, base + 1.8), 1), "%"),
                    ]
                )

            # 3. Climate records
            clim_records = []
            clim_id = ds_ids["Climate and Environment"]
            for idx, reg in enumerate(regions):
                rain_base = 1950.0 + (idx % 6) * 185.0
                temp_base = 26.8 + (idx % 5) * 0.35
                clim_records.extend(
                    [
                        (clim_id, reg.psgc_code, reg.name, "Annual Rainfall", 2020, round(rain_base, 1), "mm"),
                        (clim_id, reg.psgc_code, reg.name, "Annual Rainfall", 2022, round(rain_base + 110.0, 1), "mm"),
                        (clim_id, reg.psgc_code, reg.name, "Annual Rainfall", 2024, round(rain_base + 65.0, 1), "mm"),
                        (clim_id, reg.psgc_code, reg.name, "Mean Temperature", 2020, round(temp_base, 2), "°C"),
                        (clim_id, reg.psgc_code, reg.name, "Mean Temperature", 2022, round(temp_base + 0.15, 2), "°C"),
                        (clim_id, reg.psgc_code, reg.name, "Mean Temperature", 2024, round(temp_base + 0.32, 2), "°C"),
                    ]
                )

            upsert_rec = """
                INSERT INTO dataset_records (
                    dataset_id, psgc_code, location_name, indicator_name, year, value, unit
                ) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (dataset_id, psgc_code, indicator_name, year) DO UPDATE SET
                    value = EXCLUDED.value,
                    unit = EXCLUDED.unit;
            """
            cur.executemany(upsert_rec, [*pop_records, *urb_records, *clim_records])

            for cat, did in ds_ids.items():
                cur.execute(
                    """
                    UPDATE datasets
                    SET record_count = (SELECT COUNT(*) FROM dataset_records WHERE dataset_id = %s::uuid)
                    WHERE id = %s::uuid
                    """,
                    (did, did),
                )
        conn.commit()


if __name__ == "__main__":
    seed_analysis_datasets()
    print("Seeded Phase 6 demonstration indicator datasets for all 3 categories.")
