export const DATASET_CATEGORIES = [
  "Population and Demographics",
  "Urban and Regional Development",
  "Climate and Environment",
  "Education and Human Capital",
  "Agriculture and Food Security",
] as const;

export type DatasetCategory = (typeof DATASET_CATEGORIES)[number];

export interface DatasetItem {
  id: string;
  name: string;
  category: string;
  source: string;
  source_url: string;
  coverage: string;
  date_range: string;
  units: string;
  description: string;
  file_format: string;
  record_count: number;
  is_demonstration: boolean;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface DatasetListResponse {
  count: number;
  items: DatasetItem[];
}

export interface DatasetValidationErrorItem {
  row: number | null;
  column: string | null;
  code: string;
  message: string;
}

export interface DatasetRecordItem {
  psgc_code: string;
  location_name: string;
  indicator_name: string;
  year: number;
  value: number;
  unit: string;
}

export interface DatasetPreviewResponse {
  valid: boolean;
  filename: string;
  total_rows: number;
  valid_rows: number;
  columns: string[];
  preview_rows: DatasetRecordItem[];
  errors: DatasetValidationErrorItem[];
  detected_date_range: string;
  detected_indicators: string[];
}

export interface DatasetDetailResponse {
  dataset: DatasetItem;
  records: DatasetRecordItem[];
}
