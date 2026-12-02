"use client";

import { Skeleton } from "@/components/common/Skeleton";
import type { GeoLocationItem } from "@/types/geo";
import { cn } from "@/lib/utils";

interface RegionSelectorProps {
  regions: GeoLocationItem[];
  provinces: GeoLocationItem[];
  municipalities: GeoLocationItem[];
  selectedRegionCode: string;
  selectedProvinceCode: string;
  selectedMunicipalityCode: string;
  loadingRegions?: boolean;
  loadingProvinces?: boolean;
  loadingMunicipalities?: boolean;
  onRegionChange: (code: string) => void;
  onProvinceChange: (code: string) => void;
  onMunicipalityChange: (code: string) => void;
  showProvince?: boolean;
  showMunicipality?: boolean;
  className?: string;
}

export function RegionSelector({
  regions,
  provinces,
  municipalities,
  selectedRegionCode,
  selectedProvinceCode,
  selectedMunicipalityCode,
  loadingRegions = false,
  loadingProvinces = false,
  loadingMunicipalities = false,
  onRegionChange,
  onProvinceChange,
  onMunicipalityChange,
  showProvince = true,
  showMunicipality = true,
  className,
}: RegionSelectorProps) {
  return (
    <div className={cn("grid flex-1 gap-3 sm:grid-cols-2 lg:grid-cols-4", className)}>
      {/* Country (Fixed to Philippines) */}
      <div className="flex flex-col gap-1">
        <label
          htmlFor="country-select"
          className="text-xs font-medium text-muted-foreground"
        >
          Country
        </label>
        <select
          id="country-select"
          value="0000000000"
          disabled
          className="h-9 rounded-md border border-input bg-muted/60 px-3 text-sm text-foreground opacity-90"
        >
          <option value="0000000000">Philippines (PSGC)</option>
        </select>
      </div>

      {/* Region (18 Administrative Regions) */}
      <div className="flex flex-col gap-1">
        <label
          htmlFor="region-select"
          className="text-xs font-medium text-muted-foreground"
        >
          Region ({regions.length || 18})
        </label>
        {loadingRegions ? (
          <Skeleton className="h-9 w-full rounded-md" />
        ) : (
          <select
            id="region-select"
            value={selectedRegionCode}
            onChange={(e) => onRegionChange(e.target.value)}
            className="h-9 rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none"
          >
            <option value="">All 18 Regions</option>
            {regions.map((region) => (
              <option key={region.psgc_code} value={region.psgc_code}>
                {region.name}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Province / District */}
      {showProvince && (
        <div className="flex flex-col gap-1">
          <label
            htmlFor="province-select"
            className="text-xs font-medium text-muted-foreground"
          >
            Province / District ({loadingProvinces ? "..." : provinces.length})
          </label>
          {loadingProvinces ? (
            <Skeleton className="h-9 w-full rounded-md" />
          ) : (
            <select
              id="province-select"
              value={selectedProvinceCode}
              onChange={(e) => onProvinceChange(e.target.value)}
              disabled={provinces.length === 0}
              className="h-9 rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none disabled:opacity-60"
            >
              <option value="">
                {selectedRegionCode ? "All Provinces in Region" : "Select Province / District"}
              </option>
              {provinces.map((prov) => (
                <option key={prov.psgc_code} value={prov.psgc_code}>
                  {prov.name}
                </option>
              ))}
            </select>
          )}
        </div>
      )}

      {/* City / Municipality */}
      {showMunicipality && (
        <div className="flex flex-col gap-1">
          <label
            htmlFor="municipality-select"
            className="text-xs font-medium text-muted-foreground"
          >
            City / Municipality ({loadingMunicipalities ? "..." : municipalities.length})
          </label>
          {loadingMunicipalities ? (
            <Skeleton className="h-9 w-full rounded-md" />
          ) : (
            <select
              id="municipality-select"
              value={selectedMunicipalityCode}
              onChange={(e) => onMunicipalityChange(e.target.value)}
              disabled={!selectedProvinceCode || municipalities.length === 0}
              className="h-9 rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none disabled:opacity-60"
            >
              <option value="">
                {selectedProvinceCode
                  ? "All Cities / Municipalities"
                  : "Select a province first"}
              </option>
              {municipalities.map((muni) => (
                <option key={muni.psgc_code} value={muni.psgc_code}>
                  {muni.name}
                </option>
              ))}
            </select>
          )}
        </div>
      )}
    </div>
  );
}
