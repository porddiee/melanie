-- Phase 8: Canonical Database Views for Geographic Locations, Analysis Results, and Prediction Results

CREATE OR REPLACE VIEW geographic_locations AS
SELECT
    psgc_code,
    name,
    geo_level,
    parent_psgc_code,
    region_psgc_code,
    province_psgc_code,
    area_km2,
    has_boundary,
    created_at
FROM psgc_locations;

CREATE OR REPLACE VIEW analysis_results AS
SELECT
    id,
    title,
    region_psgc_code,
    province_psgc_code,
    location_name,
    indicator,
    status,
    created_at
FROM analysis_records;

CREATE OR REPLACE VIEW prediction_results AS
SELECT
    pr.id,
    pr.title,
    pr.region_psgc_code,
    pr.province_psgc_code,
    pr.location_name,
    pr.horizon_years,
    pr.model_name,
    pr.status,
    mm.mae,
    mm.rmse,
    mm.r2,
    pr.created_at
FROM prediction_records pr
LEFT JOIN model_metadata mm ON mm.prediction_id = pr.id;
