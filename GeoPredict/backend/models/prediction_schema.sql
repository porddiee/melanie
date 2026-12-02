-- Phase 7: ML Model Metadata Persistence

CREATE TABLE IF NOT EXISTS model_metadata (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prediction_id UUID REFERENCES prediction_records(id) ON DELETE CASCADE,
    psgc_code VARCHAR(10) NOT NULL REFERENCES psgc_locations(psgc_code),
    category VARCHAR(100) NOT NULL,
    indicator_name VARCHAR(150) NOT NULL,
    model_name VARCHAR(120) NOT NULL,
    validation_method VARCHAR(150) NOT NULL,
    training_points INTEGER NOT NULL,
    horizon_years INTEGER NOT NULL,
    mae DOUBLE PRECISION NOT NULL,
    rmse DOUBLE PRECISION NOT NULL,
    r2 DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_model_metadata_created ON model_metadata (created_at DESC);
