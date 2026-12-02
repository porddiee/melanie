"use client";

import type { ReactNode } from "react";
import { RotateCcw, SlidersHorizontal } from "lucide-react";
import { RegionSelector } from "@/components/common/RegionSelector";
import { Button } from "@/components/ui/button";
import type { PhilippinesGeoState } from "@/hooks/usePhilippinesGeo";
import { cn } from "@/lib/utils";

interface FilterPanelProps {
  geo: PhilippinesGeoState;
  showProvince?: boolean;
  showMunicipality?: boolean;
  extraFilters?: ReactNode;
  className?: string;
}

export function FilterPanel({
  geo,
  showProvince = true,
  showMunicipality = true,
  extraFilters,
  className,
}: FilterPanelProps) {
  return (
    <section
      aria-label="Geographic Filters"
      className={cn(
        "rounded-xl border border-border bg-card p-4 text-card-foreground shadow-xs",
        className
      )}
    >
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-1 flex-wrap items-end gap-4">
          <div className="hidden items-center gap-2 self-center pr-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground xl:flex">
            <SlidersHorizontal className="h-4 w-4 text-primary" />
            <span>PSGC</span>
          </div>

          <RegionSelector
            regions={geo.regions}
            provinces={geo.provinces}
            municipalities={geo.municipalities}
            selectedRegionCode={geo.selectedRegionCode}
            selectedProvinceCode={geo.selectedProvinceCode}
            selectedMunicipalityCode={geo.selectedMunicipalityCode}
            loadingRegions={geo.loadingRegions}
            loadingProvinces={geo.loadingProvinces}
            loadingMunicipalities={geo.loadingMunicipalities}
            onRegionChange={geo.setRegionCode}
            onProvinceChange={geo.setProvinceCode}
            onMunicipalityChange={geo.setMunicipalityCode}
            showProvince={showProvince}
            showMunicipality={showMunicipality}
          />

          {extraFilters}
        </div>

        <Button variant="outline" size="sm" onClick={geo.reset}>
          <RotateCcw className="mr-1.5 h-3.5 w-3.5" />
          Reset
        </Button>
      </div>
    </section>
  );
}
