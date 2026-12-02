-- GeoPredict Dashboard & Activity Tables (Supabase PostgreSQL)

CREATE TABLE IF NOT EXISTS datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    source VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    coverage VARCHAR(150) NOT NULL,
    file_format VARCHAR(50) NOT NULL,
    record_count INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(40) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analysis_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    region_psgc_code VARCHAR(10) REFERENCES psgc_locations(psgc_code),
    province_psgc_code VARCHAR(10) REFERENCES psgc_locations(psgc_code),
    location_name VARCHAR(255) NOT NULL,
    indicator VARCHAR(120) NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'completed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS prediction_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    region_psgc_code VARCHAR(10) REFERENCES psgc_locations(psgc_code),
    province_psgc_code VARCHAR(10) REFERENCES psgc_locations(psgc_code),
    location_name VARCHAR(255) NOT NULL,
    horizon_years INTEGER NOT NULL,
    model_name VARCHAR(120) NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'completed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_analysis_records_created ON analysis_records (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_prediction_records_created ON prediction_records (created_at DESC);
