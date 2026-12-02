"""Apply Phase 5 dataset provenance schema and update PSGC dataset metadata."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg

from app.config import get_settings


def migrate_datasets_schema() -> None:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured in .env")

    ddl_path = Path(__file__).resolve().parent.parent / "models" / "datasets_schema.sql"
    ddl_sql = ddl_path.read_text(encoding="utf-8")

    update_psgc_sql = """
        UPDATE datasets
        SET
            category = 'Urban and Regional Development',
            source_url = 'https://psa.gov.ph/classification/psgc',
            date_range = '2026-Q3',
            units = 'Geographic Units & km2',
            description = 'Official Philippine Standard Geographic Code (PSGC) reference hierarchy and boundaries.',
            is_demonstration = FALSE,
            updated_at = NOW()
        WHERE name IN (
            'PSGC 18 Administrative Region Boundaries',
            'Philippine Provincial & District Boundaries',
            'Philippine Cities & Municipalities Masterlist'
        );
    """

    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(ddl_sql)
            cur.execute(update_psgc_sql)
        conn.commit()


if __name__ == "__main__":
    migrate_datasets_schema()
    print("Migrated Phase 5 dataset provenance schema successfully.")
