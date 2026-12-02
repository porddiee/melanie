"""Ingest official PSA OpenSTAT Solid Waste Disposal Facilities (2008-2025) into Climate and Environment."""

import csv
import io
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
import psycopg

from app.config import get_settings
from utils.ingest_psa_edu_agri import (
    _build_region_lookup,
    _decode_csv,
    _match_region,
    _parse_float,
    _upsert_dataset_and_records,
)

ENV_URL = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/3A/3003A5DSWD1.px"


def ingest_psa_environment() -> int:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    reg_lookup = _build_region_lookup()

    body = {
        "query": [
            {"code": "Year", "selection": {"filter": "all", "values": ["*"]}},
            {"code": "Region", "selection": {"filter": "all", "values": ["*"]}},
            # 3 = Materials Recovery Facility, 4 = Sanitary Landfill
            {"code": "Type of Disposal", "selection": {"filter": "item", "values": ["3", "4"]}},
        ],
        "response": {"format": "csv"},
    }
    csv_text = _decode_csv(httpx.post(ENV_URL, json=body, timeout=45).content)
    rows = list(csv.DictReader(io.StringIO(csv_text)))

    records: List[Tuple[str, str, str, int, float, str]] = []
    seen = set()

    for row in rows:
        yr_str = (row.get("Year") or "").strip()
        if not yr_str.isdigit():
            continue
        yr = int(yr_str)
        loc_match = _match_region(row.get("Region", ""), reg_lookup)
        if not loc_match:
            continue
        psgc_code, official_name = loc_match

        for col_name, indicator_name in (
            ("Materials Recovery Facility", "Materials Recovery Facilities"),
            ("Sanitary Landfill", "Sanitary Landfills"),
        ):
            val = _parse_float(row.get(col_name, ""))
            if val is None:
                continue
            key = (psgc_code, indicator_name, yr)
            if key in seen:
                continue
            seen.add(key)
            records.append((psgc_code, official_name, indicator_name, yr, round(val), "facilities"))

    with psycopg.connect(settings.database_url, connect_timeout=20) as conn:
        _upsert_dataset_and_records(
            conn,
            name="PSA Solid Waste Disposal Facilities by Region (2008-2025)",
            category="Climate and Environment",
            source="Philippine Statistics Authority (PSA) OpenSTAT",
            source_url=ENV_URL,
            coverage="Philippines & Administrative Regions",
            date_range="2008-2025",
            units="facilities",
            description="Official PSA/DENR-EMB number of Materials Recovery Facilities and Sanitary Landfills by region from 2008 to 2025.",
            records=records,
        )
        conn.commit()

    return len(records)


if __name__ == "__main__":
    cnt = ingest_psa_environment()
    print(f"Ingested official PSA Environment dataset: {cnt} records")
