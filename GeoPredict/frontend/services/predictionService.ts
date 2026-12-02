import { apiRequest } from "@/lib/api-client";
import type { DatasetCategory } from "@/types/datasets";
import type {
  PredictionHistoryResponse,
  PredictionOptionsResponse,
  PredictionRequest,
  PredictionResponse,
} from "@/types/prediction";

export const predictionService = {
  getOptions: (category: DatasetCategory): Promise<PredictionOptionsResponse> =>
    apiRequest<PredictionOptionsResponse>(
      `/api/v1/prediction/options?category=${encodeURIComponent(category)}`
    ),

  run: (payload: PredictionRequest): Promise<PredictionResponse> =>
    apiRequest<PredictionResponse>("/api/v1/prediction/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getHistory: (limit = 10): Promise<PredictionHistoryResponse> =>
    apiRequest<PredictionHistoryResponse>(
      `/api/v1/prediction/history?limit=${limit}`
    ),
};
