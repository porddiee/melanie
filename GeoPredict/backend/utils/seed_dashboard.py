"""Initialize dashboard tables and seed verified PSGC dataset metadata in Supabase."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg

from app.config import get_settings
from services.geo_service import (
    get_all_municipalities,
    get_all_provinces,
    get_all_regions,
)


def seed_dashboard_schema() -> int:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured in .env")

    ddl_path = Path(__file__).resolve().parent.parent / "models" / "dashboard_schema.sql"
    ddl_sql = ddl_path.read_text(encoding="utf-8")

    regions_count = len(get_all_regions())
    provinces_count = len(get_all_provinces())
    munis_count = len(get_all_municipalities())

    datasets_rows = [
        (
            "PSGC 18 Administrative Region Boundaries",
            "PSA / NAMRIA (PSGC 2026-3Q)",
            "Geographic Boundaries",
            f"National ({regions_count} Regions)",
            "CSV + GeoJSON",
            regions_count,
            "active",
        ),
        (
            "Philippine Provincial & District Boundaries",
            "PSA / NAMRIA (PSGC 2026-3Q)",
            "Geographic Boundaries",
            f"82 Provinces + 6 NCR/SGU ({provinces_count} ADM2)",
            "CSV + GeoJSON",
            provinces_count,
            "active",
        ),
        (
            "Philippine Cities & Municipalities Masterlist",
            "PSA (PSGC 2026-3Q)",
            "Geographic Reference",
            f"{munis_count} Cities & Municipalities",
            "CSV + PostgreSQL",
            munis_count,
            "active",
        ),
    ]

    upsert_sql = """
        INSERT INTO datasets (
            name, source, category, coverage, file_format, record_count, status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (name) DO UPDATE SET
            source = EXCLUDED.source,
            category = EXCLUDED.category,
            coverage = EXCLUDED.coverage,
            file_format = EXCLUDED.file_format,
            record_count = EXCLUDED.record_count,
            status = EXCLUDED.status;
    """

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(ddl_sql)
            cur.executemany(upsert_sql, datasets_rows)
        conn.commit()

    return len(datasets_rows)


if __name__ == "__main__":
    count = seed_dashboard_schema()
    print(f"Initialized dashboard schema and seeded {count} active datasets.")
