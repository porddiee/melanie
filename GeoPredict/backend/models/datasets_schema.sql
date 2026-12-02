-- Phase 5: Dataset Provenance & Validated Indicator Records

ALTER TABLE datasets
    ADD COLUMN IF NOT EXISTS source_url TEXT NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS date_range VARCHAR(100) NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS units VARCHAR(100) NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS description TEXT NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS is_demonstration BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

CREATE TABLE IF NOT EXISTS dataset_records (
    id BIGSERIAL PRIMARY KEY,
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    psgc_code VARCHAR(10) NOT NULL REFERENCES psgc_locations(psgc_code),
    location_name VARCHAR(255) NOT NULL,
    indicator_name VARCHAR(150) NOT NULL,
    year INTEGER NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    unit VARCHAR(100) NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (dataset_id, psgc_code, indicator_name, year)
);

CREATE INDEX IF NOT EXISTS idx_dataset_records_dataset ON dataset_records (dataset_id);
CREATE INDEX IF NOT EXISTS idx_dataset_records_psgc ON dataset_records (psgc_code);
CREATE INDEX IF NOT EXISTS idx_dataset_records_indicator_year ON dataset_records (indicator_name, year);
