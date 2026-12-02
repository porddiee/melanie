"""Ingest official PSA OpenSTAT Education and Agriculture datasets into GeoPredict."""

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
from services.geo_service import get_all_provinces, get_all_regions
from utils.psgc import PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME

EDU_URL = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/1C/0131C2BNTP1.px"
AGRI_URL = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2E/CS/0012E4EVCP0.px"


def _decode_csv(raw_bytes: bytes) -> str:
    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw_bytes.decode("cp1252")


def _clean_name(raw: str) -> str:
    s = raw.lstrip(".").strip()
    s = re.sub(r"\s+\d+/\s*$", "", s)
    s = re.sub(r"\s*\*\s*$", "", s)
    s = s.lower().replace("ñ", "n").replace("'", "").replace("-", " ")
    return re.sub(r"\s+", " ", s).strip()


def _parse_float(raw: str) -> Optional[float]:
    s = (raw or "").strip().replace(",", "")
    if not s or s in {"-", "..", "...", "n/a"}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _build_region_lookup() -> Dict[str, Tuple[str, str]]:
    lookup: Dict[str, Tuple[str, str]] = {}
    for reg in get_all_regions():
        cn = _clean_name(reg.name)
        lookup[cn] = (reg.psgc_code, reg.name)
        short = re.sub(r"\s*\([^)]*\)", "", cn).strip()
        lookup[short] = (reg.psgc_code, reg.name)
        for m in re.findall(r"\(([^)]+)\)", cn):
            lookup[m.strip()] = (reg.psgc_code, reg.name)

    # Common PSA OpenSTAT regional label variants
    aliases = {
        "ncr": ("1300000000", "National Capital Region (NCR)"),
        "national capital region": ("1300000000", "National Capital Region (NCR)"),
        "car": ("1400000000", "Cordillera Administrative Region (CAR)"),
        "ilocos region": ("0100000000", "Region I (Ilocos Region)"),
        "cagayan valley": ("0200000000", "Region II (Cagayan Valley)"),
        "central luzon": ("0300000000", "Region III (Central Luzon)"),
        "calabarzon": ("0400000000", "Region IV-A (CALABARZON)"),
        "region iv a (calabarzon)": ("0400000000", "Region IV-A (CALABARZON)"),
        "mimaropa": ("1700000000", "MIMAROPA Region"),
        "mimaropa region": ("1700000000", "MIMAROPA Region"),
        "region iv b (mimaropa)": ("1700000000", "MIMAROPA Region"),
        "bicol region": ("0500000000", "Region V (Bicol Region)"),
        "western visayas": ("0600000000", "Region VI (Western Visayas)"),
        "central visayas": ("0700000000", "Region VII (Central Visayas)"),
        "eastern visayas": ("0800000000", "Region VIII (Eastern Visayas)"),
        "zamboanga peninsula": ("0900000000", "Region IX (Zamboanga Peninsula)"),
        "northern mindanao": ("1000000000", "Region X (Northern Mindanao)"),
        "davao region": ("1100000000", "Region XI (Davao Region)"),
        "soccsksargen": ("1200000000", "Region XII (SOCCSKSARGEN)"),
        "caraga": ("1600000000", "Region XIII (Caraga)"),
        "region xiii (caraga)": ("1600000000", "Region XIII (Caraga)"),
        "armm": ("1900000000", "Bangsamoro Autonomous Region In Muslim Mindanao (BARMM)"),
        "barmm": ("1900000000", "Bangsamoro Autonomous Region In Muslim Mindanao (BARMM)"),
        "armm/barmm": ("1900000000", "Bangsamoro Autonomous Region In Muslim Mindanao (BARMM)"),
        "bangsamoro autonomous region in muslim mindanao": (
            "1900000000",
            "Bangsamoro Autonomous Region In Muslim Mindanao (BARMM)",
        ),
        "nir": ("1800000000", "Negros Island Region (NIR)"),
    }
    lookup.update(aliases)
    return lookup


def _build_province_lookup() -> Dict[str, Tuple[str, str]]:
    lookup: Dict[str, Tuple[str, str]] = {}
    for p in get_all_provinces():
        cn = _clean_name(p.name)
        lookup[cn] = (p.psgc_code, p.name)
        no_paren = re.sub(r"\s*\([^)]*\)", "", cn).strip()
        lookup[no_paren] = (p.psgc_code, p.name)
    # PSA historical/variant province names
    lookup["davao occidental"] = ("1108600000", "Davao Occidental")
    lookup["compostela valley"] = ("1108200000", "Davao de Oro")
    lookup["davao de oro"] = ("1108200000", "Davao de Oro")
    lookup["western samar"] = ("0806000000", "Samar (Western Samar)")
    lookup["samar"] = ("0806000000", "Samar (Western Samar)")
    lookup["north cotabato"] = ("1204700000", "Cotabato (North Cotabato)")
    lookup["cotabato"] = ("1204700000", "Cotabato (North Cotabato)")
    return lookup


def _match_region(raw_name: str, reg_lookup: Dict[str, Tuple[str, str]]) -> Optional[Tuple[str, str]]:
    cn = _clean_name(raw_name)
    if cn == "philippines":
        return (PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME)
    if cn in reg_lookup:
        return reg_lookup[cn]
    no_paren = re.sub(r"\s*\([^)]*\)", "", cn).strip()
    if no_paren in reg_lookup:
        return reg_lookup[no_paren]
    for k, v in reg_lookup.items():
        if len(k) >= 4 and (k in cn or cn in k):
            return v
    return None


def _upsert_dataset_and_records(
    conn: psycopg.Connection,
    *,
    name: str,
    category: str,
    source: str,
    source_url: str,
    coverage: str,
    date_range: str,
    units: str,
    description: str,
    records: List[Tuple[str, str, str, int, float, str]],
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO datasets (
                name, category, source, source_url, coverage,
                date_range, units, description, file_format,
                record_count, is_demonstration, status, updated_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'CSV', %s, FALSE, 'active', NOW())
            ON CONFLICT (name) DO UPDATE SET
                category = EXCLUDED.category,
                source = EXCLUDED.source,
                source_url = EXCLUDED.source_url,
                coverage = EXCLUDED.coverage,
                date_range = EXCLUDED.date_range,
                units = EXCLUDED.units,
                description = EXCLUDED.description,
                record_count = EXCLUDED.record_count,
                is_demonstration = FALSE,
                status = 'active',
                updated_at = NOW()
            RETURNING id::text
            """,
            (
                name,
                category,
                source,
                source_url,
                coverage,
                date_range,
                units,
                description,
                len(records),
            ),
        )
        dataset_id = cur.fetchone()[0]
        cur.execute("DELETE FROM dataset_records WHERE dataset_id = %s::uuid", (dataset_id,))
        cur.executemany(
            """
            INSERT INTO dataset_records (
                dataset_id, psgc_code, location_name, indicator_name, year, value, unit
            ) VALUES (%s::uuid, %s, %s, %s, %s, %s, %s)
            """,
            [(dataset_id, *rec) for rec in records],
        )


def ingest_education_and_agriculture() -> Tuple[int, int]:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    reg_lookup = _build_region_lookup()
    prov_lookup = _build_province_lookup()

    # 1. Fetch Education: Public School Teachers by Region (SY 2004-2005 to 2022-2023)
    edu_meta = httpx.get(EDU_URL, timeout=20).json()
    sy_var = edu_meta["variables"][2]
    edu_body = {
        "query": [
            {"code": "Geolocation", "selection": {"filter": "all", "values": ["*"]}},
            {"code": "Level of Education", "selection": {"filter": "all", "values": ["*"]}},
            {"code": "School Year", "selection": {"filter": "all", "values": ["*"]}},
        ],
        "response": {"format": "csv"},
    }
    edu_csv = _decode_csv(httpx.post(EDU_URL, json=edu_body, timeout=45).content)
    edu_rows = list(csv.DictReader(io.StringIO(edu_csv)))

    sy_cols = [c for c in edu_rows[0].keys() if re.match(r"^\d{4}-\d{4}$", c.strip())]
    edu_totals: Dict[Tuple[str, str, int], float] = {}
    for row in edu_rows:
        loc_match = _match_region(row.get("Geolocation", ""), reg_lookup)
        if not loc_match:
            continue
        psgc_code, official_name = loc_match
        for sy_col in sy_cols:
            val = _parse_float(row.get(sy_col, ""))
            if val is None:
                continue
            end_yr = int(sy_col.split("-")[1])
            key = (psgc_code, official_name, end_yr)
            edu_totals[key] = edu_totals.get(key, 0.0) + val

    edu_records: List[Tuple[str, str, str, int, float, str]] = [
        (psgc, name, "Public School Teachers", yr, round(total), "teachers")
        for (psgc, name, yr), total in sorted(edu_totals.items())
    ]

    # 2. Fetch Agriculture: Palay & Corn Annual Production (2015-2026)
    agri_body = {
        "query": [
            {"code": "Ecosystem/Croptype", "selection": {"filter": "item", "values": ["2", "5"]}},
            {"code": "Geolocation", "selection": {"filter": "all", "values": ["*"]}},
            {"code": "Year", "selection": {"filter": "item", "values": [str(i) for i in range(28, 40)]}},
            {"code": "Period", "selection": {"filter": "item", "values": ["6"]}},
        ],
        "response": {"format": "csv"},
    }
    agri_csv = _decode_csv(httpx.post(AGRI_URL, json=agri_body, timeout=60).content)
    agri_rows = list(csv.DictReader(io.StringIO(agri_csv)))

    agri_records: List[Tuple[str, str, str, int, float, str]] = []
    seen_agri = set()
    year_cols = [c for c in agri_rows[0].keys() if "Annual" in c]

    for row in agri_rows:
        crop = (row.get("Ecosystem/Croptype") or "").strip()
        indicator = f"{crop} Production"
        raw_geo = row.get("Geolocation", "")
        dots = len(raw_geo) - len(raw_geo.lstrip("."))
        cn = _clean_name(raw_geo)

        loc_match: Optional[Tuple[str, str]] = None
        if dots == 0 and cn == "philippines":
            loc_match = (PSGC_COUNTRY_CODE, PSGC_COUNTRY_NAME)
        elif dots == 2:
            loc_match = _match_region(raw_geo, reg_lookup)
        elif dots == 4:
            loc_match = prov_lookup.get(cn)
            if not loc_match:
                no_paren = re.sub(r"\s*\([^)]*\)", "", cn).strip()
                loc_match = prov_lookup.get(no_paren)

        if not loc_match:
            continue

        psgc_code, official_name = loc_match
        for col in year_cols:
            yr_match = re.search(r"(\d{4})", col)
            if not yr_match:
                continue
            yr = int(yr_match.group(1))
            val = _parse_float(row.get(col, ""))
            if val is None:
                continue
            dedup = (psgc_code, indicator, yr)
            if dedup in seen_agri:
                continue
            seen_agri.add(dedup)
            agri_records.append(
                (psgc_code, official_name, indicator, yr, round(val, 2), "metric tons")
            )

    with psycopg.connect(settings.database_url, connect_timeout=20) as conn:
        _upsert_dataset_and_records(
            conn,
            name="PSA Public School Teachers by Region (SY 2005-2023)",
            category="Education and Human Capital",
            source="Philippine Statistics Authority (PSA) OpenSTAT",
            source_url=EDU_URL,
            coverage="Philippines & Administrative Regions",
            date_range="2005-2023",
            units="teachers",
            description="Official PSA/DepEd number of public school teachers (Elementary, Junior High, Senior High) by region.",
            records=edu_records,
        )
        _upsert_dataset_and_records(
            conn,
            name="PSA Palay and Corn Production by Region and Province (2015-2026)",
            category="Agriculture and Food Security",
            source="Philippine Statistics Authority (PSA) OpenSTAT",
            source_url=AGRI_URL,
            coverage="Philippines, Regions, and Provinces",
            date_range="2015-2026",
            units="metric tons",
            description="Official PSA annual volume of production in metric tons for Palay and Corn across Philippine regions and provinces.",
            records=agri_records,
        )
        conn.commit()

    return len(edu_records), len(agri_records)


if __name__ == "__main__":
    edu_cnt, agri_cnt = ingest_education_and_agriculture()
    print(f"Ingested official PSA datasets: Education={edu_cnt} records, Agriculture={agri_cnt} records")
