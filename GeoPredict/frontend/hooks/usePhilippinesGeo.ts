"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError } from "@/lib/api-client";
import { geoService, type GeoBoundaryCollection } from "@/services/geoService";
import type { GeoLocationItem } from "@/types/geo";

export interface PhilippinesGeoState {
  regions: GeoLocationItem[];
  provinces: GeoLocationItem[];
  municipalities: GeoLocationItem[];
  boundaries: GeoBoundaryCollection | null;
  selectedRegionCode: string;
  selectedProvinceCode: string;
  selectedMunicipalityCode: string;
  boundaryLevel: "region" | "province";
  loadingRegions: boolean;
  loadingProvinces: boolean;
  loadingMunicipalities: boolean;
  loadingBoundaries: boolean;
  error: string | null;
  setRegionCode: (code: string) => void;
  setProvinceCode: (code: string) => void;
  setMunicipalityCode: (code: string) => void;
  setBoundaryLevel: (level: "region" | "province") => void;
  reset: () => void;
}

export function usePhilippinesGeo(
  initialRegionCode = ""
): PhilippinesGeoState {
  const [regions, setRegions] = useState<GeoLocationItem[]>([]);
  const [provinceState, setProvinceState] = useState<{
    key: string;
    items: GeoLocationItem[];
  }>({ key: "", items: [] });
  const [muniState, setMuniState] = useState<{
    key: string;
    items: GeoLocationItem[];
  }>({ key: "", items: [] });
  const [boundaryState, setBoundaryState] = useState<{
    key: string;
    data: GeoBoundaryCollection | null;
  }>({ key: "", data: null });

  const [selectedRegionCode, setSelectedRegionCode] =
    useState<string>(initialRegionCode);
  const [selectedProvinceCode, setSelectedProvinceCode] = useState<string>("");
  const [selectedMunicipalityCode, setSelectedMunicipalityCode] =
    useState<string>("");
  const [boundaryLevel, setBoundaryLevel] = useState<"region" | "province">(
    initialRegionCode ? "province" : "region"
  );

  const [loadingRegions, setLoadingRegions] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const provinceKey = selectedRegionCode || "ALL";
  const loadingProvinces = provinceState.key !== provinceKey;
  const loadingMunicipalities =
    Boolean(selectedProvinceCode) && muniState.key !== selectedProvinceCode;

  const effectiveLevel = selectedRegionCode ? "province" : boundaryLevel;
  const activeBoundaryKey = `${effectiveLevel}:${selectedRegionCode || "ALL"}`;
  const loadingBoundaries = boundaryState.key !== activeBoundaryKey;

  useEffect(() => {
    let active = true;
    geoService
      .getRegions()
      .then((res) => {
        if (!active) return;
        setRegions(res.items);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load Philippine regions."
        );
      })
      .finally(() => {
        if (active) setLoadingRegions(false);
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    geoService
      .getProvinces(selectedRegionCode || undefined)
      .then((res) => {
        if (!active) return;
        setProvinceState({ key: provinceKey, items: res.items });
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load provinces."
        );
        setProvinceState({ key: provinceKey, items: [] });
      });

    return () => {
      active = false;
    };
  }, [selectedRegionCode, provinceKey]);

  useEffect(() => {
    if (!selectedProvinceCode) return;

    let active = true;
    geoService
      .getMunicipalities(selectedProvinceCode)
      .then((res) => {
        if (!active) return;
        setMuniState({ key: selectedProvinceCode, items: res.items });
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load cities and municipalities."
        );
        setMuniState({ key: selectedProvinceCode, items: [] });
      });

    return () => {
      active = false;
    };
  }, [selectedProvinceCode]);

  useEffect(() => {
    let active = true;
    geoService
      .getBoundaries(effectiveLevel, selectedRegionCode || undefined)
      .then((gj) => {
        if (!active) return;
        setBoundaryState({ key: activeBoundaryKey, data: gj });
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load GeoJSON boundaries."
        );
        setBoundaryState({ key: activeBoundaryKey, data: null });
      });

    return () => {
      active = false;
    };
  }, [effectiveLevel, selectedRegionCode, activeBoundaryKey]);

  const setRegionCode = useCallback((code: string) => {
    setSelectedRegionCode(code);
    setSelectedProvinceCode("");
    setSelectedMunicipalityCode("");
    setMuniState({ key: "", items: [] });
    setBoundaryLevel(code ? "province" : "region");
  }, []);

  const setProvinceCode = useCallback((code: string) => {
    setSelectedProvinceCode(code);
    setSelectedMunicipalityCode("");
    if (!code) setMuniState({ key: "", items: [] });
  }, []);

  const setMunicipalityCode = useCallback((code: string) => {
    setSelectedMunicipalityCode(code);
  }, []);

  const reset = useCallback(() => {
    setSelectedRegionCode("");
    setSelectedProvinceCode("");
    setSelectedMunicipalityCode("");
    setMuniState({ key: "", items: [] });
    setBoundaryLevel("region");
  }, []);

  return {
    regions,
    provinces: provinceState.items,
    municipalities: selectedProvinceCode ? muniState.items : [],
    boundaries: boundaryState.data,
    selectedRegionCode,
    selectedProvinceCode,
    selectedMunicipalityCode,
    boundaryLevel,
    loadingRegions,
    loadingProvinces,
    loadingMunicipalities,
    loadingBoundaries,
    error,
    setRegionCode,
    setProvinceCode,
    setMunicipalityCode,
    setBoundaryLevel,
    reset,
  };
}
