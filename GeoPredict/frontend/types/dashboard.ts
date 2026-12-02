export interface DashboardStats {
  total_regions: number;
  total_provinces: number;
  available_datasets: number;
  completed_analyses: number;
}

export interface RegionalOverview {
  psgc_code: string;
  name: string;
  geo_level: string;
  area_km2: number | null;
  province_count: number;
  municipality_count: number;
  population: number | null;
  population_growth: number | null;
  population_density: number | null;
  has_population_data: boolean;
}

export interface RecentActivityItem {
  id: string;
  activity_type: "analysis" | "prediction";
  title: string;
  location_name: string;
  region_psgc_code: string | null;
  status: string;
  created_at: string;
}

export interface DashboardSummaryResponse {
  stats: DashboardStats;
  regional_overview: RegionalOverview;
  recent_activities: RecentActivityItem[];
  database_connected: boolean;
}

export type ChoroplethMetric = "population" | "density" | "palay";

export interface ChoroplethRegionItem {
  psgc_code: string;
  name: string;
  value: number;
  formatted_value: string;
  growth_pct: number | null;
  area_km2: number | null;
}

export interface ChoroplethResponse {
  metric: string;
  label: string;
  unit: string;
  year: number;
  items: ChoroplethRegionItem[];
}
