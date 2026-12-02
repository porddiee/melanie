export interface GeoLocationItem {
  psgc_code: string;
  name: string;
  geo_level: string;
  parent_psgc_code: string | null;
  region_psgc_code: string | null;
  province_psgc_code: string | null;
  area_km2: number | null;
  has_boundary: boolean;
}

export interface GeoLocationListResponse {
  count: number;
  items: GeoLocationItem[];
}

export interface GeoValidationIssue {
  category: string;
  severity: string;
  psgc_code: string | null;
  message: string;
}

export interface GeoValidationReport {
  valid: boolean;
  region_count: number;
  province_count: number;
  adm2_total_count: number;
  municipality_count: number;
  duplicate_psgc_count: number;
  missing_parent_count: number;
  invalid_name_count: number;
  missing_geometry_count: number;
  hierarchy_error_count: number;
  issues: GeoValidationIssue[];
}

export interface GeoBoundaryProperties {
  psgc_code: string;
  name: string;
  geo_level?: string;
  adm1_psgc?: string;
  adm2_psgc?: string;
  area_km2?: number;
}
