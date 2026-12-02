import { apiRequest } from "@/lib/api-client";
import type {
  ChoroplethMetric,
  ChoroplethResponse,
  DashboardSummaryResponse,
} from "@/types/dashboard";

export const dashboardService = {
  getSummary: (regionCode?: string): Promise<DashboardSummaryResponse> => {
    const query = regionCode
      ? `?region_code=${encodeURIComponent(regionCode)}`
      : "";
    return apiRequest<DashboardSummaryResponse>(
      `/api/v1/dashboard/summary${query}`
    );
  },

  getChoropleth: (
    metric: ChoroplethMetric = "population"
  ): Promise<ChoroplethResponse> =>
    apiRequest<ChoroplethResponse>(
      `/api/v1/dashboard/choropleth?metric=${encodeURIComponent(metric)}`
    ),
};
