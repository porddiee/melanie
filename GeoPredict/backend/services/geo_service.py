import csv
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from schemas.geo import GeoLocationItem
from utils.exceptions import GeoPredictException
from utils.psgc import (
    PSGC_COUNTRY_CODE,
    PSGC_DATA_DIR,
    normalize_psgc_code,
    parse_optional_float,
)


def _read_csv_rows(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        raise GeoPredictException(
            message=f"Required PSGC dataset file not found: {path.name}",
            code="PSGC_DATA_MISSING",
            status_code=500,
        )
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


@lru_cache
def _boundary_code_index() -> Dict[str, Set[str]]:
    """Scan local GeoJSON files and return sets of PSGC codes that have geometry."""
    region_codes: Set[str] = set()
    province_codes: Set[str] = set()

    regions_gj = PSGC_DATA_DIR / "geojson" / "regions_all.json"
    if regions_gj.exists():
        data = json.loads(regions_gj.read_text(encoding="utf-8"))
        for feature in data.get("features", []):
            if feature.get("geometry"):
                code = normalize_psgc_code(feature.get("properties", {}).get("adm1_psgc"))
                if code:
                    region_codes.add(code)

    prov_dir = PSGC_DATA_DIR / "geojson" / "provinces_by_region"
    if prov_dir.exists():
        for gj_file in prov_dir.glob("*.json"):
            data = json.loads(gj_file.read_text(encoding="utf-8"))
            for feature in data.get("features", []):
                if feature.get("geometry"):
                    code = normalize_psgc_code(feature.get("properties", {}).get("adm2_psgc"))
                    if code:
                        province_codes.add(code)

    return {"region": region_codes, "province": province_codes}


@lru_cache
def get_all_regions() -> List[GeoLocationItem]:
    """Load all 18 official Philippine administrative regions."""
    rows = _read_csv_rows(PSGC_DATA_DIR / "PH_Adm1_Regions.csv")
    boundary_codes = _boundary_code_index()["region"]

    items: List[GeoLocationItem] = []
    for row in rows:
        psgc_code = normalize_psgc_code(row.get("adm1_psgc"))
        items.append(
            GeoLocationItem(
                psgc_code=psgc_code,
                name=(row.get("adm1_en") or "").strip(),
                geo_level=(row.get("geo_level") or "Reg").strip() or "Reg",
                parent_psgc_code=PSGC_COUNTRY_CODE,
                region_psgc_code=psgc_code,
                province_psgc_code=None,
                area_km2=parse_optional_float(row.get("area_km2")),
                has_boundary=psgc_code in boundary_codes,
            )
        )
    return sorted(items, key=lambda x: x.psgc_code)


@lru_cache
def get_all_provinces() -> List[GeoLocationItem]:
    """Load all official Philippine provinces, NCR districts, and special ADM2 units."""
    rows = _read_csv_rows(PSGC_DATA_DIR / "PH_Adm2_ProvDists.csv")
    boundary_codes = _boundary_code_index()["province"]

    items: List[GeoLocationItem] = []
    for row in rows:
        region_code = normalize_psgc_code(row.get("adm1_psgc"))
        psgc_code = normalize_psgc_code(row.get("adm2_psgc"))
        raw_level = (row.get("geo_level") or "").strip()
        items.append(
            GeoLocationItem(
                psgc_code=psgc_code,
                name=(row.get("adm2_en") or "").strip(),
                geo_level=raw_level if raw_level else "SGU",
                parent_psgc_code=region_code,
                region_psgc_code=region_code,
                province_psgc_code=psgc_code,
                area_km2=parse_optional_float(row.get("area_km2")),
                has_boundary=psgc_code in boundary_codes,
            )
        )
    return sorted(items, key=lambda x: x.name)


@lru_cache
def get_all_municipalities() -> List[GeoLocationItem]:
    """Load all official Philippine cities and municipalities."""
    rows = _read_csv_rows(PSGC_DATA_DIR / "PH_Adm3_MuniCities.csv")

    items: List[GeoLocationItem] = []
    for row in rows:
        region_code = normalize_psgc_code(row.get("adm1_psgc"))
        province_code = normalize_psgc_code(row.get("adm2_psgc"))
        psgc_code = normalize_psgc_code(row.get("adm3_psgc"))
        items.append(
            GeoLocationItem(
                psgc_code=psgc_code,
                name=(row.get("adm3_en") or "").strip(),
                geo_level=(row.get("geo_level") or "Mun").strip() or "Mun",
                parent_psgc_code=province_code,
                region_psgc_code=region_code,
                province_psgc_code=province_code,
                area_km2=parse_optional_float(row.get("area_km2")),
                has_boundary=False,
            )
        )
    return sorted(items, key=lambda x: x.name)


def list_provinces(region_code: Optional[str] = None) -> List[GeoLocationItem]:
    """Filter provinces/districts by region PSGC code."""
    provinces = get_all_provinces()
    if not region_code:
        return provinces
    norm_region = normalize_psgc_code(region_code)
    return [p for p in provinces if p.region_psgc_code == norm_region]


def list_municipalities(
    province_code: Optional[str] = None,
    region_code: Optional[str] = None,
) -> List[GeoLocationItem]:
    """Filter cities and municipalities by province or region PSGC code."""
    munis = get_all_municipalities()
    if province_code:
        norm_prov = normalize_psgc_code(province_code)
        return [m for m in munis if m.province_psgc_code == norm_prov]
    if region_code:
        norm_region = normalize_psgc_code(region_code)
        return [m for m in munis if m.region_psgc_code == norm_region]
    return munis


def _enrich_feature_properties(feature: Dict[str, Any], level: str) -> Dict[str, Any]:
    """Ensure every GeoJSON feature carries normalized 10-digit PSGC codes."""
    props = dict(feature.get("properties") or {})
    adm1 = normalize_psgc_code(props.get("adm1_psgc"))
    adm2 = normalize_psgc_code(props.get("adm2_psgc"))

    props["adm1_psgc"] = adm1
    if level == "region":
        props["psgc_code"] = adm1
        props["name"] = props.get("adm1_en", "")
    else:
        props["adm2_psgc"] = adm2
        props["psgc_code"] = adm2
        props["name"] = props.get("adm2_en", "")

    return {
        "type": "Feature",
        "geometry": feature.get("geometry"),
        "properties": props,
    }


def get_boundaries(level: str = "region", region_code: Optional[str] = None) -> Dict[str, Any]:
    """Return GeoJSON FeatureCollection for regions or provinces."""
    if level not in {"region", "province"}:
        raise GeoPredictException(
            message=f"Unsupported boundary level '{level}'. Use 'region' or 'province'.",
            code="INVALID_BOUNDARY_LEVEL",
            status_code=400,
        )

    if level == "region":
        path = PSGC_DATA_DIR / "geojson" / "regions_all.json"
        if not path.exists():
            raise GeoPredictException(
                message="Philippine regional GeoJSON boundary file is missing.",
                code="BOUNDARY_NOT_FOUND",
                status_code=404,
            )
        raw = json.loads(path.read_text(encoding="utf-8"))
        features = [_enrich_feature_properties(f, "region") for f in raw.get("features", [])]
        if region_code:
            norm_region = normalize_psgc_code(region_code)
            features = [f for f in features if f["properties"]["psgc_code"] == norm_region]
        return {"type": "FeatureCollection", "features": features}

    prov_dir = PSGC_DATA_DIR / "geojson" / "provinces_by_region"
    if region_code:
        norm_region = normalize_psgc_code(region_code)
        unpadded = str(int(norm_region)) if norm_region.isdigit() else norm_region
        target_file = prov_dir / f"provdists-region-{unpadded}.0.001.json"
        if not target_file.exists():
            raise GeoPredictException(
                message=f"No province boundary GeoJSON found for region {norm_region}.",
                code="BOUNDARY_NOT_FOUND",
                status_code=404,
            )
        raw = json.loads(target_file.read_text(encoding="utf-8"))
        features = [_enrich_feature_properties(f, "province") for f in raw.get("features", [])]
        return {"type": "FeatureCollection", "features": features}

    all_features: List[Dict[str, Any]] = []
    for gj_file in sorted(prov_dir.glob("*.json")):
        raw = json.loads(gj_file.read_text(encoding="utf-8"))
        all_features.extend(
            _enrich_feature_properties(f, "province") for f in raw.get("features", [])
        )
    return {"type": "FeatureCollection", "features": all_features}
