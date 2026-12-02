import type { FeatureCollection, Geometry } from "geojson";
import { apiRequest } from "@/lib/api-client";
import type {
  GeoBoundaryProperties,
  GeoLocationListResponse,
  GeoValidationReport,
} from "@/types/geo";

export type GeoBoundaryCollection = FeatureCollection<
  Geometry,
  GeoBoundaryProperties
>;

export const geoService = {
  getRegions: (): Promise<GeoLocationListResponse> =>
    apiRequest<GeoLocationListResponse>("/api/v1/geography/regions"),

  getProvinces: (regionCode?: string): Promise<GeoLocationListResponse> => {
    const query = regionCode
      ? `?region_code=${encodeURIComponent(regionCode)}`
      : "";
    return apiRequest<GeoLocationListResponse>(
      `/api/v1/geography/provinces${query}`
    );
  },

  getMunicipalities: (
    provinceCode?: string,
    regionCode?: string
  ): Promise<GeoLocationListResponse> => {
    const params = new URLSearchParams();
    if (provinceCode) params.set("province_code", provinceCode);
    if (regionCode) params.set("region_code", regionCode);
    const qs = params.toString();
    return apiRequest<GeoLocationListResponse>(
      `/api/v1/geography/cities${qs ? `?${qs}` : ""}`
    );
  },

  getBoundaries: (
    level: "region" | "province" = "region",
    regionCode?: string
  ): Promise<GeoBoundaryCollection> => {
    const params = new URLSearchParams({ level });
    if (regionCode) params.set("region_code", regionCode);
    return apiRequest<GeoBoundaryCollection>(
      `/api/v1/geography/boundaries?${params.toString()}`
    );
  },

  validate: (): Promise<GeoValidationReport> =>
    apiRequest<GeoValidationReport>("/api/v1/geography/validate"),
};
