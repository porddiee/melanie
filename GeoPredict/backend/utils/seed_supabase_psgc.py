"""Seed official PSGC locations into Supabase PostgreSQL."""

from pathlib import Path
import sys

# Ensure backend root is on sys.path when invoked directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg

from app.config import get_settings
from services.geo_service import (
    get_all_municipalities,
    get_all_provinces,
    get_all_regions,
)
from utils.psgc import PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME


def seed_psgc_locations() -> int:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured in .env")

    ddl_path = Path(__file__).resolve().parent.parent / "models" / "geo_schema.sql"
    ddl_sql = ddl_path.read_text(encoding="utf-8")

    regions = get_all_regions()
    provinces = get_all_provinces()
    municipalities = get_all_municipalities()

    records = [
        (PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME, "Country", None, None, None, None, True),
        *[
            (
                item.psgc_code,
                item.name,
                item.geo_level,
                item.parent_psgc_code,
                item.region_psgc_code,
                item.province_psgc_code,
                item.area_km2,
                item.has_boundary,
            )
            for item in [*regions, *provinces, *municipalities]
        ],
    ]

    upsert_sql = """
        INSERT INTO psgc_locations (
            psgc_code, name, geo_level, parent_psgc_code,
            region_psgc_code, province_psgc_code, area_km2, has_boundary
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (psgc_code) DO UPDATE SET
            name = EXCLUDED.name,
            geo_level = EXCLUDED.geo_level,
            parent_psgc_code = EXCLUDED.parent_psgc_code,
            region_psgc_code = EXCLUDED.region_psgc_code,
            province_psgc_code = EXCLUDED.province_psgc_code,
            area_km2 = EXCLUDED.area_km2,
            has_boundary = EXCLUDED.has_boundary;
    """

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(ddl_sql)
            cur.executemany(upsert_sql, records)
        conn.commit()

    return len(records)


if __name__ == "__main__":
    count = seed_psgc_locations()
    print(f"Seeded {count} PSGC locations into Supabase PostgreSQL.")
