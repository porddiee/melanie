import { apiRequest } from "@/lib/api-client";
import type {
  AnalysisHistoryResponse,
  AnalysisOptionsResponse,
  AnalysisRequest,
  AnalysisResponse,
} from "@/types/analysis";
import type { DatasetCategory } from "@/types/datasets";

export const analysisService = {
  getOptions: (category: DatasetCategory): Promise<AnalysisOptionsResponse> =>
    apiRequest<AnalysisOptionsResponse>(
      `/api/v1/analysis/options?category=${encodeURIComponent(category)}`
    ),

  run: (payload: AnalysisRequest): Promise<AnalysisResponse> =>
    apiRequest<AnalysisResponse>("/api/v1/analysis/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getHistory: (limit = 10): Promise<AnalysisHistoryResponse> =>
    apiRequest<AnalysisHistoryResponse>(`/api/v1/analysis/history?limit=${limit}`),
};
