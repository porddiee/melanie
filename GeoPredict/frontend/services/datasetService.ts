import { apiRequest } from "@/lib/api-client";
import type {
  DatasetDetailResponse,
  DatasetItem,
  DatasetListResponse,
  DatasetPreviewResponse,
} from "@/types/datasets";

export const datasetService = {
  list: (search?: string, category?: string): Promise<DatasetListResponse> => {
    const params = new URLSearchParams();
    if (search && search.trim()) params.set("search", search.trim());
    if (category && category !== "ALL") params.set("category", category);
    const qs = params.toString();
    return apiRequest<DatasetListResponse>(
      `/api/v1/datasets${qs ? `?${qs}` : ""}`
    );
  },

  previewCsv: (file: File): Promise<DatasetPreviewResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<DatasetPreviewResponse>("/api/v1/datasets/preview", {
      method: "POST",
      body: formData,
    });
  },

  importCsv: (formData: FormData): Promise<DatasetItem> =>
    apiRequest<DatasetItem>("/api/v1/datasets/upload", {
      method: "POST",
      body: formData,
    }),

  getDetail: (id: string): Promise<DatasetDetailResponse> =>
    apiRequest<DatasetDetailResponse>(`/api/v1/datasets/${encodeURIComponent(id)}`),

  deleteDataset: (id: string): Promise<void> =>
    apiRequest<void>(`/api/v1/datasets/${encodeURIComponent(id)}`, {
      method: "DELETE",
    }),
};
