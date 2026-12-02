import type { AnalysisDataSource, HistoricalPoint } from "@/types/analysis";
import type { DatasetCategory } from "@/types/datasets";
import type { GeoLocationItem } from "@/types/geo";

export type HorizonYears = 1 | 3 | 5 | 10;

export interface PredictionRequest {
  psgc_code: string;
  category: DatasetCategory;
  indicator_name?: string;
  horizon_years: HorizonYears;
}

export interface PredictedPoint {
  year: number;
  predicted_value: number;
  estimated_growth_pct: number | null;
  unit: string;
  is_estimate: boolean;
}

export interface PredictionMetrics {
  mae: number;
  rmse: number;
  r2: number | null;
  validation_method: string;
  training_points: number;
}

export interface PredictionOptionsResponse {
  category: string;
  indicators: string[];
  min_year: number | null;
  max_year: number | null;
}

export interface PredictionHistoryItem {
  id: string;
  title: string;
  region_psgc_code: string | null;
  location_name: string;
  horizon_years: number;
  model_name: string;
  status: string;
  mae: number | null;
  rmse: number | null;
  r2: number | null;
  created_at: string;
}

export interface PredictionHistoryResponse {
  count: number;
  items: PredictionHistoryItem[];
}

export interface PredictionResponse {
  can_predict: boolean;
  location: GeoLocationItem;
  category: string;
  indicator_name: string;
  unit: string;
  horizon_years: number;
  historical_series: HistoricalPoint[];
  predicted_series: PredictedPoint[];
  model_name: string;
  metrics: PredictionMetrics | null;
  summary: string;
  limitations: string[];
  data_sources: AnalysisDataSource[];
}
