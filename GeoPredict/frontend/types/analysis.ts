import type { DatasetCategory } from "@/types/datasets";
import type { GeoLocationItem } from "@/types/geo";

export interface AnalysisRequest {
  psgc_code: string;
  category: DatasetCategory;
  indicator_name?: string;
  start_year?: number;
  end_year?: number;
}

export interface AnalysisStatItem {
  label: string;
  value: string;
  unit: string;
  note: string;
}

export interface HistoricalPoint {
  year: number;
  value: number;
  unit: string;
}

export interface RegionalComparisonItem {
  psgc_code: string;
  location_name: string;
  value: number;
  unit: string;
  is_selected: boolean;
}

export interface AnalysisDataSource {
  name: string;
  source: string;
  source_url: string;
  date_range: string;
  is_demonstration: boolean;
}

export interface AnalysisOptionsResponse {
  category: string;
  indicators: string[];
  min_year: number | null;
  max_year: number | null;
}

export interface AnalysisHistoryItem {
  id: string;
  title: string;
  region_psgc_code: string | null;
  province_psgc_code: string | null;
  location_name: string;
  indicator: string;
  status: string;
  created_at: string;
}

export interface AnalysisHistoryResponse {
  count: number;
  items: AnalysisHistoryItem[];
}

export interface AnalysisResponse {
  has_data: boolean;
  location: GeoLocationItem;
  category: string;
  indicator_name: string;
  unit: string;
  start_year: number | null;
  end_year: number | null;
  available_indicators: string[];
  stats: AnalysisStatItem[];
  historical_series: HistoricalPoint[];
  regional_comparisons: RegionalComparisonItem[];
  summary: string;
  data_sources: AnalysisDataSource[];
}
