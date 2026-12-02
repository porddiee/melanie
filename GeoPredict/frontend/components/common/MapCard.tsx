"use client";

import type { ReactNode } from "react";
import dynamic from "next/dynamic";
import { Info, Layers } from "lucide-react";
import { MapSkeleton } from "@/components/common/Skeleton";
import type { PhilippinesGeoState } from "@/hooks/usePhilippinesGeo";
import type { ChoroplethResponse } from "@/types/dashboard";
import { cn } from "@/lib/utils";

const PhilippinesMap = dynamic(
  () => import("@/components/common/PhilippinesMap"),
  {
    ssr: false,
    loading: () => <MapSkeleton heightClass="h-full border-0" />,
  }
);

interface MapCardProps {
  title?: string;
  description?: string;
  geo: PhilippinesGeoState;
  choropleth?: ChoroplethResponse | null;
  headerActions?: ReactNode;
  onRegionClick?: (code: string) => void;
  heightClassName?: string;
  className?: string;
}

export function MapCard({
  title = "Philippines Spatial Map",
  description = "Click a region or province polygon to drill down using official PSGC boundaries.",
  geo,
  choropleth = null,
  headerActions,
  onRegionClick,
  heightClassName = "h-[380px] sm:h-[440px]",
  className,
}: MapCardProps) {
  const effectiveLevel = geo.selectedRegionCode ? "province" : geo.boundaryLevel;
  const selectedMuni = geo.municipalities.find(
    (m) => m.psgc_code === geo.selectedMunicipalityCode
  );

  return (
    <section
      className={cn(
        "flex flex-col rounded-xl border border-border bg-card p-5 text-card-foreground shadow-xs",
        className
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold tracking-tight text-foreground">
            {title}
          </h2>
          <p className="mt-1 text-xs text-muted-foreground">{description}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {headerActions}
          <span className="inline-flex items-center gap-1.5 rounded-md border border-border bg-secondary/60 px-2.5 py-1 text-xs font-medium text-foreground">
            <Layers className="h-3.5 w-3.5 text-primary" />
            {effectiveLevel === "region"
              ? "18 Regions"
              : "Provinces / Districts"}
          </span>
        </div>
      </div>

      {selectedMuni && !selectedMuni.has_boundary && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-border bg-secondary/40 px-3 py-2 text-xs text-foreground">
          <Info className="h-4 w-4 shrink-0 text-primary" />
          <span>
            Selected <strong>{selectedMuni.name}</strong> (PSGC{" "}
            <code className="font-mono">{selectedMuni.psgc_code}</code>).
            Municipal-level polygon boundaries are not loaded; displaying parent
            province boundary.
          </span>
        </div>
      )}

      <div
        className={cn(
          "relative mt-4 w-full overflow-hidden rounded-lg border border-border bg-muted/30",
          heightClassName
        )}
      >
        <PhilippinesMap
          boundaries={geo.boundaries}
          selectedRegionCode={geo.selectedRegionCode}
          selectedProvinceCode={geo.selectedProvinceCode}
          boundaryLevel={effectiveLevel}
          choropleth={choropleth}
          onSelectRegion={onRegionClick ?? geo.setRegionCode}
          onSelectProvince={geo.setProvinceCode}
        />
        {geo.loadingBoundaries && (
          <div
            aria-label="Updating map boundaries"
            className="pointer-events-none absolute inset-0 z-10 flex items-center justify-center bg-background/55 backdrop-blur-[1px]"
          >
            <div className="h-full w-full animate-pulse bg-[#E8DCC3]/30" />
          </div>
        )}
      </div>

      {/* Map Legend */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
        {choropleth && effectiveLevel === "region" ? (
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium text-foreground">{choropleth.label}:</span>
            <span>Low</span>
            <div className="flex items-center overflow-hidden rounded-xs border border-border">
              <span className="h-3 w-5 bg-[#E8DCC3]" />
              <span className="h-3 w-5 bg-[#B5BFA1]" />
              <span className="h-3 w-5 bg-[#7C967A]" />
              <span className="h-3 w-5 bg-[#466E56]" />
              <span className="h-3 w-5 bg-[#244C3A]" />
            </div>
            <span>High</span>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-4">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs border border-[#244C3A] bg-[#E8DCC3]" />
              {effectiveLevel === "region" ? "Region Boundary" : "Province / District"}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-3 w-3 rounded-xs border border-[#244C3A] bg-[#244C3A]" />
              Selected Feature
            </span>
          </div>
        )}

        <span>
          {geo.loadingBoundaries
            ? "Loading GeoJSON..."
            : `${geo.boundaries?.features.length ?? 0} features rendered`}
        </span>
      </div>
    </section>
  );
}
