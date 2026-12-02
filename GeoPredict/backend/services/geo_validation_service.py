from typing import List, Set

from schemas.geo import GeoValidationIssue, GeoValidationReport
from services.geo_service import (
    get_all_municipalities,
    get_all_provinces,
    get_all_regions,
)


def validate_psgc_dataset() -> GeoValidationReport:
    """Validate PSGC codes, parent hierarchy, names, and GeoJSON boundary coverage."""
    regions = get_all_regions()
    provinces = get_all_provinces()
    municipalities = get_all_municipalities()

    issues: List[GeoValidationIssue] = []

    # 1. Verify official 18 regions & 82 provinces
    if len(regions) != 18:
        issues.append(
            GeoValidationIssue(
                category="region_count",
                severity="error",
                message=f"Expected 18 administrative regions, found {len(regions)}.",
            )
        )

    official_provinces = [p for p in provinces if p.geo_level == "Prov"]
    if len(official_provinces) != 82:
        issues.append(
            GeoValidationIssue(
                category="province_count",
                severity="error",
                message=f"Expected 82 official provinces, found {len(official_provinces)}.",
            )
        )

    # 2. Duplicate PSGC codes across all levels
    seen_codes: Set[str] = set()
    duplicate_count = 0
    for item in [*regions, *provinces, *municipalities]:
        if item.psgc_code in seen_codes:
            duplicate_count += 1
            issues.append(
                GeoValidationIssue(
                    category="duplicate_psgc",
                    severity="error",
                    psgc_code=item.psgc_code,
                    message=f"Duplicate PSGC code detected: {item.psgc_code} ({item.name}).",
                )
            )
        seen_codes.add(item.psgc_code)

    # 3. Invalid geographic names
    invalid_name_count = 0
    for item in [*regions, *provinces, *municipalities]:
        if not item.name or len(item.name.strip()) < 2:
            invalid_name_count += 1
            issues.append(
                GeoValidationIssue(
                    category="invalid_name",
                    severity="error",
                    psgc_code=item.psgc_code,
                    message=f"Invalid or empty geographic name for PSGC {item.psgc_code}.",
                )
            )

    # 4. Missing parent relationships & hierarchy consistency
    region_codes = {r.psgc_code for r in regions}
    province_map = {p.psgc_code: p for p in provinces}

    missing_parent_count = 0
    hierarchy_error_count = 0

    for prov in provinces:
        if not prov.parent_psgc_code or prov.parent_psgc_code not in region_codes:
            missing_parent_count += 1
            issues.append(
                GeoValidationIssue(
                    category="missing_parent",
                    severity="error",
                    psgc_code=prov.psgc_code,
                    message=f"Province/District {prov.name} ({prov.psgc_code}) references unknown region {prov.parent_psgc_code}.",
                )
            )

    for muni in municipalities:
        parent_prov = province_map.get(muni.parent_psgc_code or "")
        if not parent_prov:
            missing_parent_count += 1
            issues.append(
                GeoValidationIssue(
                    category="missing_parent",
                    severity="error",
                    psgc_code=muni.psgc_code,
                    message=f"Municipality/City {muni.name} ({muni.psgc_code}) references unknown province {muni.parent_psgc_code}.",
                )
            )
        elif parent_prov.region_psgc_code != muni.region_psgc_code:
            hierarchy_error_count += 1
            issues.append(
                GeoValidationIssue(
                    category="hierarchy_mismatch",
                    severity="error",
                    psgc_code=muni.psgc_code,
                    message=(
                        f"{muni.name} ({muni.psgc_code}) has region {muni.region_psgc_code}, "
                        f"but parent {parent_prov.name} belongs to {parent_prov.region_psgc_code}."
                    ),
                )
            )

    # 5. Missing geometry at region & province/district levels
    missing_geometry_count = 0
    for item in [*regions, *provinces]:
        if not item.has_boundary:
            missing_geometry_count += 1
            issues.append(
                GeoValidationIssue(
                    category="missing_geometry",
                    severity="warning",
                    psgc_code=item.psgc_code,
                    message=f"No GeoJSON boundary geometry found for {item.name} ({item.psgc_code}).",
                )
            )

    has_errors = any(issue.severity == "error" for issue in issues)

    return GeoValidationReport(
        valid=not has_errors,
        region_count=len(regions),
        province_count=len(official_provinces),
        adm2_total_count=len(provinces),
        municipality_count=len(municipalities),
        duplicate_psgc_count=duplicate_count,
        missing_parent_count=missing_parent_count,
        invalid_name_count=invalid_name_count,
        missing_geometry_count=missing_geometry_count,
        hierarchy_error_count=hierarchy_error_count,
        issues=issues,
    )
