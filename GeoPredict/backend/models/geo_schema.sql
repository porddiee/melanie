-- GeoPredict Philippine Standard Geographic Code (PSGC) Reference Table
-- Supports: Country -> Region (18) -> Province/District (82 Prov + Dist/SGU) -> City/Municipality -> Barangay

CREATE TABLE IF NOT EXISTS psgc_locations (
    psgc_code VARCHAR(10) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    geo_level VARCHAR(20) NOT NULL,
    parent_psgc_code VARCHAR(10) REFERENCES psgc_locations(psgc_code),
    region_psgc_code VARCHAR(10),
    province_psgc_code VARCHAR(10),
    area_km2 DOUBLE PRECISION,
    has_boundary BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_psgc_locations_level ON psgc_locations (geo_level);
CREATE INDEX IF NOT EXISTS idx_psgc_locations_parent ON psgc_locations (parent_psgc_code);
CREATE INDEX IF NOT EXISTS idx_psgc_locations_region ON psgc_locations (region_psgc_code);
CREATE INDEX IF NOT EXISTS idx_psgc_locations_province ON psgc_locations (province_psgc_code);
