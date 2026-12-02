import { apiRequest } from "@/lib/api-client";
import type { HealthResponse, ReadinessResponse } from "@/types/api";

export const healthService = {
  getHealth: (): Promise<HealthResponse> =>
    apiRequest<HealthResponse>("/api/v1/health"),

  getReadiness: (): Promise<ReadinessResponse> =>
    apiRequest<ReadinessResponse>("/api/v1/health/ready"),
};
