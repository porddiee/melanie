"""Ingest official PSA OpenSTAT 2010-2024 Population Census into GeoPredict."""

import csv
import io
import re
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
import psycopg

from app.config import get_settings
from services.geo_service import (
    get_all_municipalities,
    get_all_provinces,
    get_all_regions,
)
from utils.psgc import PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME

PSA_URL = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/1A/PO_2024/0211A6DAPG0.px"
RAW_CSV_PATH = Path(__file__).resolve().parent.parent / "datasets" / "psa_popcen_2010_2024.csv"

YEARS = (
    (2010, "Total Population (01 May 2010)"),
    (2015, "Total Population (01 August 2015)"),
    (2020, "Total Population (01 May 2020)"),
    (2024, "Total Population (01 July 2024)"),
)


def _clean_name(raw: str) -> str:
    # Remove leading dots and trailing PSA footnote markers like " 1/", " 2/", "*"
    s = raw.lstrip(".").strip()
    s = re.sub(r"\s+\d+/\s*$", "", s)
    s = re.sub(r"\s*\*\s*$", "", s)
    # Normalize parentheticals/punctuation for matching
    s = s.lower().replace("ñ", "n").replace("'", "").replace("-", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _strip_city_prefix(norm: str) -> str:
    # "city of caloocan" <-> "caloocan city"
    if norm.startswith("city of "):
        return norm[len("city of ") :].strip()
    if norm.endswith(" city"):
        return norm[: -len(" city")].strip()
    return norm


def _parse_float(raw: str) -> Optional[float]:
    s = (raw or "").strip().replace(",", "")
    if not s or s in {"-", "..", "..."}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def ingest_psa_population() -> Tuple[int, int, int, int]:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    if not RAW_CSV_PATH.exists():
        body = {
            "query": [
                {
                    "code": "Parameter",
                    "selection": {"filter": "item", "values": ["0", "1", "2", "3"]},
                }
            ],
            "response": {"format": "csv"},
        }
        r = httpx.post(PSA_URL, json=body, timeout=60)
        r.raise_for_status()
        RAW_CSV_PATH.write_bytes(r.content)

    raw_bytes = RAW_CSV_PATH.read_bytes()
    try:
        csv_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        csv_text = raw_bytes.decode("cp1252")
    rows = list(csv.DictReader(io.StringIO(csv_text)))

    regions = get_all_regions()
    provinces = get_all_provinces()
    munis = get_all_municipalities()

    # Build normalized lookup indexes scoped by parent PSGC code
    reg_by_name: Dict[str, Tuple[str, str]] = {}
    for reg in regions:
        cn = _clean_name(reg.name)
        reg_by_name[cn] = (reg.psgc_code, reg.name)
        # Also index without parentheticals or region prefix e.g. "ncr", "car", "nir", "barmm"
        short = re.sub(r"\s*\([^)]*\)", "", cn).strip()
        reg_by_name[short] = (reg.psgc_code, reg.name)
        for m in re.findall(r"\(([^)]+)\)", cn):
            reg_by_name[m.strip()] = (reg.psgc_code, reg.name)
    reg_by_name["national captial region (ncr)"] = ("1300000000", "National Capital Region (NCR)")
    reg_by_name["mimaropa region"] = ("1700000000", "MIMAROPA Region")
    reg_by_name["region iv a (calabarzon)"] = ("0400000000", "Region IV-A (CALABARZON)")
    reg_by_name["region xiii (caraga)"] = ("1600000000", "Region XIII (Caraga)")
    reg_by_name["bangsamoro autonomous region in muslim mindanao (barmm)"] = (
        "1900000000",
        "Bangsamoro Autonomous Region In Muslim Mindanao (BARMM)",
    )

    prov_by_reg: Dict[str, Dict[str, Tuple[str, str]]] = {}
    for p in provinces:
        r_code = p.region_psgc_code or ""
        prov_by_reg.setdefault(r_code, {})
        cn = _clean_name(p.name)
        prov_by_reg[r_code][cn] = (p.psgc_code, p.name)
        prov_by_reg[r_code][_strip_city_prefix(cn)] = (p.psgc_code, p.name)

    muni_by_prov: Dict[str, Dict[str, Tuple[str, str]]] = {}
    muni_by_reg: Dict[str, Dict[str, Tuple[str, str]]] = {}
    for m in munis:
        p_code = m.province_psgc_code or ""
        r_code = m.region_psgc_code or ""
        muni_by_prov.setdefault(p_code, {})
        muni_by_reg.setdefault(r_code, {})
        cn = _clean_name(m.name)
        no_paren = re.sub(r"\s*\([^)]*\)", "", cn).strip()
        for key in {cn, _strip_city_prefix(cn), no_paren, _strip_city_prefix(no_paren)}:
            muni_by_prov[p_code].setdefault(key, (m.psgc_code, m.name))
            muni_by_reg[r_code].setdefault(key, (m.psgc_code, m.name))

    current_region_code = ""
    current_prov_code = ""
    matched_records: List[Tuple[str, str, str, int, float, str]] = []
    matched_counts = {"country": 0, "region": 0, "province": 0, "muni": 0}
    seen_psgc_years = set()

    for row in rows:
        raw_loc = row.get("Geographic Location", "")
        dots = len(raw_loc) - len(raw_loc.lstrip("."))
        cn = _clean_name(raw_loc)
        stripped = _strip_city_prefix(cn)

        psgc_match: Optional[Tuple[str, str]] = None

        if dots == 0 and cn == "philippines":
            psgc_match = (PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME)
            matched_counts["country"] += 1
        elif dots == 2:
            psgc_match = reg_by_name.get(cn)
            if not psgc_match:
                no_paren = re.sub(r"\s*\([^)]*\)", "", cn).strip()
                psgc_match = reg_by_name.get(no_paren)
            if not psgc_match:
                for k, v in reg_by_name.items():
                    if k and (k in cn or cn in k):
                        psgc_match = v
                        break
            current_region_code = psgc_match[0] if psgc_match else ""
            current_prov_code = ""
            if psgc_match:
                matched_counts["region"] += 1
        elif dots == 4 and current_region_code:
            # In NCR, 4 dots are cities/municipalities directly under NCR
            if current_region_code == "1300000000":
                psgc_match = muni_by_reg.get(current_region_code, {}).get(cn) or muni_by_reg.get(current_region_code, {}).get(stripped)
                if psgc_match:
                    matched_counts["muni"] += 1
            else:
                psgc_match = prov_by_reg.get(current_region_code, {}).get(cn) or prov_by_reg.get(current_region_code, {}).get(stripped)
                current_prov_code = psgc_match[0] if psgc_match else ""
                if psgc_match:
                    matched_counts["province"] += 1
        elif dots == 6 and current_region_code:
            if current_prov_code:
                psgc_match = muni_by_prov.get(current_prov_code, {}).get(cn) or muni_by_prov.get(current_prov_code, {}).get(stripped)
            if not psgc_match:
                psgc_match = muni_by_reg.get(current_region_code, {}).get(cn) or muni_by_reg.get(current_region_code, {}).get(stripped)
            if psgc_match:
                matched_counts["muni"] += 1

        if not psgc_match:
            continue

        psgc_code, official_name = psgc_match
        for yr, col_name in YEARS:
            val = _parse_float(row.get(col_name, ""))
            if val is None:
                continue
            if (psgc_code, yr) in seen_psgc_years:
                continue
            seen_psgc_years.add((psgc_code, yr))
            matched_records.append(
                (psgc_code, official_name, "Population", yr, val, "persons")
            )

    dataset_name = "PSA Census of Population (2010, 2015, 2020, 2024 POPCEN)"
    with psycopg.connect(settings.database_url, connect_timeout=20) as conn:
        with conn.cursor() as cur:
            # Deactivate the old demo population dataset so official PSA data is primary
            cur.execute(
                """
                UPDATE datasets
                SET status = 'archived', updated_at = NOW()
                WHERE name = 'Philippine Regional Population Series (Demo)'
                """
            )

            cur.execute(
                """
                INSERT INTO datasets (
                    name, category, source, source_url, coverage,
                    date_range, units, description, file_format,
                    record_count, is_demonstration, status, updated_at
                ) VALUES (
                    %s,
                    'Population and Demographics',
                    'Philippine Statistics Authority (PSA) OpenSTAT',
                    %s,
                    'Philippines, 18 Regions, 82 Provinces & LGUs',
                    '2010-2024',
                    'persons',
                    'Official PSA Census Population (2010, 2015, 2020, and 01 July 2024 POPCEN) retrieved from PSA OpenSTAT PXWeb API.',
                    'CSV',
                    %s,
                    FALSE,
                    'active',
                    NOW()
                )
                ON CONFLICT (name) DO UPDATE SET
                    record_count = EXCLUDED.record_count,
                    is_demonstration = FALSE,
                    status = 'active',
                    updated_at = NOW()
                RETURNING id::text
                """,
                (dataset_name, PSA_URL, len(matched_records)),
            )
            dataset_id = cur.fetchone()[0]

            cur.execute("DELETE FROM dataset_records WHERE dataset_id = %s::uuid", (dataset_id,))
            cur.executemany(
                """
                INSERT INTO dataset_records (
                    dataset_id, psgc_code, location_name, indicator_name, year, value, unit
                ) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s)
                """,
                [(dataset_id, *rec) for rec in matched_records],
            )
        conn.commit()

    return (
        matched_counts["country"],
        matched_counts["region"],
        matched_counts["province"],
        matched_counts["muni"],
    )


if __name__ == "__main__":
    c, r, p, m = ingest_psa_population()
    print(f"Ingested official PSA POPCEN 2010-2024: country={c}, regions={r}, provinces={p}, munis={m}")
