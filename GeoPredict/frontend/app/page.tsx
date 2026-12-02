"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Database,
  Globe2,
  MapPin,
  RefreshCw,
  TrendingUp,
} from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { MapCard } from "@/components/common/MapCard";
import {
  Skeleton,
  StatCardSkeleton,
  TableSkeleton,
} from "@/components/common/Skeleton";
import { StatisticCard } from "@/components/common/StatisticCard";
import { Button } from "@/components/ui/button";
import { useDashboardSummary } from "@/hooks/useDashboardSummary";
import { usePhilippinesGeo } from "@/hooks/usePhilippinesGeo";
import { dashboardService } from "@/services/dashboardService";
import type { ChoroplethMetric, ChoroplethResponse } from "@/types/dashboard";

const MAP_LAYERS: { id: ChoroplethMetric; label: string }[] = [
  { id: "population", label: "Population" },
  { id: "density", label: "Density" },
  { id: "palay", label: "Palay" },
];

export default function DashboardPage() {
  const router = useRouter();
  const geo = usePhilippinesGeo();
  const {
    data: summary,
    loading: summaryLoading,
    error: summaryError,
    refresh: refreshSummary,
  } = useDashboardSummary(geo.selectedRegionCode || undefined);

  const [metric, setMetric] = useState<ChoroplethMetric>("population");
  const [choropleth, setChoropleth] = useState<ChoroplethResponse | null>(null);

  useEffect(() => {
    let active = true;
    dashboardService
      .getChoropleth(metric)
      .then((res) => {
        if (active) setChoropleth(res);
      })
      .catch(() => {
        if (active) setChoropleth(null);
      });

    return () => {
      active = false;
    };
  }, [metric]);

  const handleMapRegionClick = (psgcCode: string) => {
    router.push(`/analysis?region=${encodeURIComponent(psgcCode)}`);
  };

  const overview = summary?.regional_overview;
  const topRegions = choropleth?.items.slice(0, 5) ?? [];
  const topMax = topRegions[0]?.value || 1;

  return (
    <div className="space-y-6">
      {/* 1. Forest Green Hero + Quick Actions */}
      <section className="rounded-xl border border-[#1B3A2C] bg-[#244C3A] px-6 py-6 text-white shadow-sm">
        <div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
          <div className="space-y-2">
            <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
              GeoPredict
            </h2>
            <p className="text-sm font-medium text-[#E8DCC3]">
              Understand Regions. Predict Development.
            </p>

            {/* National Snapshot Strip */}
            <div className="flex flex-wrap items-center gap-x-5 gap-y-1 pt-1.5 text-xs text-[#E8DCC3]/90">
              <span className="tabular-nums">
                <strong className="text-white">18</strong> Regions (incl. NIR)
              </span>
              <span className="tabular-nums">
                <strong className="text-white">82</strong> Provinces
              </span>
              <span className="tabular-nums">
                <strong className="text-white">1,642</strong> Cities & Municipalities
              </span>
              <span>
                Source: <strong className="text-white">PSA OpenSTAT & PSGC 2026-3Q</strong>
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Link
              href="/analysis"
              className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-[#E8DCC3] px-4 text-sm font-semibold text-[#252B27] transition-colors hover:bg-[#dfd0b2]"
            >
              <BarChart3 className="h-4 w-4 text-[#244C3A]" />
              Explore Geographic Analysis
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/prediction"
              className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-white/25 bg-white/10 px-4 text-sm font-medium text-white transition-colors hover:bg-white/20"
            >
              <TrendingUp className="h-4 w-4 text-[#E8DCC3]" />
              Generate Regional Prediction
            </Link>
          </div>
        </div>
      </section>

      {/* API Error Handling */}
      {summaryError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive"
        >
          <div className="flex items-center gap-2.5">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{summaryError}</span>
          </div>
          <Button variant="outline" size="sm" onClick={() => void refreshSummary()}>
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
            Retry
          </Button>
        </div>
      )}

      {/* 2. Statistics Cards */}
      {summaryLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCardSkeleton />
          <StatCardSkeleton />
          <StatCardSkeleton />
          <StatCardSkeleton />
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatisticCard
            title="Total Regions"
            value={summary ? String(summary.stats.total_regions) : "18"}
            subtitle="Official PSGC administrative regions"
            icon={MapPin}
          />
          <StatisticCard
            title="Total Provinces"
            value={summary ? String(summary.stats.total_provinces) : "82"}
            subtitle="Verified PSGC provincial count"
            icon={Globe2}
          />
          <StatisticCard
            title="Available Datasets"
            value={summary ? String(summary.stats.available_datasets) : "—"}
            subtitle="Active datasets in PostgreSQL"
            icon={Database}
          />
          <StatisticCard
            title="Completed Analyses"
            value={summary ? String(summary.stats.completed_analyses) : "—"}
            subtitle="Recorded regional analysis runs"
            icon={CheckCircle2}
          />
        </div>
      )}

      {/* 3. Interactive Choropleth Map + 4. Regional Overview & Top 5 Ranking */}
      <div className="grid gap-6 lg:grid-cols-3">
        <MapCard
          className="lg:col-span-2"
          title="Philippines Choropleth Overview"
          description="Hover any region for live metrics, or click to open its Geographic Analysis page."
          geo={geo}
          choropleth={choropleth}
          onRegionClick={handleMapRegionClick}
          heightClassName="h-[420px] sm:h-[480px]"
          headerActions={
            <div
              role="group"
              aria-label="Map Choropleth Layer"
              className="inline-flex rounded-lg border border-border bg-muted p-0.5"
            >
              {MAP_LAYERS.map((layer) => (
                <button
                  key={layer.id}
                  type="button"
                  onClick={() => setMetric(layer.id)}
                  className={
                    metric === layer.id
                      ? "rounded-md bg-primary px-2.5 py-1 text-xs font-medium text-primary-foreground shadow-2xs"
                      : "rounded-md px-2.5 py-1 text-xs font-medium text-muted-foreground hover:text-foreground"
                  }
                >
                  {layer.label}
                </button>
              ))}
            </div>
          }
        />

        <div className="flex flex-col gap-6">
          {/* Regional Overview */}
          <section className="flex flex-col rounded-xl border border-border bg-card p-5 text-card-foreground shadow-xs">
            <div>
              <h2 className="text-base font-semibold tracking-tight text-foreground">
                Regional Overview
              </h2>
              <p className="mt-1 text-xs text-muted-foreground">
                Verified geographic and census metrics.
              </p>
            </div>

            <div className="mt-3">
              <label
                htmlFor="dashboard-region-select"
                className="mb-1 block text-xs font-medium text-muted-foreground"
              >
                Inspect Region
              </label>
              {geo.loadingRegions ? (
                <Skeleton className="h-9 w-full rounded-md" />
              ) : (
                <select
                  id="dashboard-region-select"
                  value={geo.selectedRegionCode}
                  onChange={(e) => geo.setRegionCode(e.target.value)}
                  className="h-9 w-full rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none"
                >
                  <option value="">Philippines (National)</option>
                  {geo.regions.map((region) => (
                    <option key={region.psgc_code} value={region.psgc_code}>
                      {region.name}
                    </option>
                  ))}
                </select>
              )}
            </div>

            {summaryLoading ? (
              <div className="mt-4 space-y-2.5">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
              </div>
            ) : overview ? (
              <div className="mt-4 space-y-3">
                <dl className="space-y-2 text-xs">
                  <div className="flex items-center justify-between border-b border-border pb-1.5">
                    <dt className="text-muted-foreground">PSGC Code</dt>
                    <dd className="font-mono font-semibold text-primary">
                      {overview.psgc_code}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between border-b border-border pb-1.5">
                    <dt className="text-muted-foreground">Land Area</dt>
                    <dd className="font-mono tabular-nums text-foreground">
                      {overview.area_km2 !== null
                        ? `${overview.area_km2.toLocaleString(undefined, { maximumFractionDigits: 1 })} km²`
                        : "—"}
                    </dd>
                  </div>
                  <div className="flex items-center justify-between border-b border-border pb-1.5">
                    <dt className="text-muted-foreground">Provinces / Cities</dt>
                    <dd className="font-medium tabular-nums text-foreground">
                      {overview.province_count} / {overview.municipality_count.toLocaleString()}
                    </dd>
                  </div>
                  {overview.has_population_data && (
                    <>
                      <div className="flex items-center justify-between border-b border-border pb-1.5">
                        <dt className="text-muted-foreground">Population (2024)</dt>
                        <dd className="font-semibold tabular-nums text-foreground">
                          {overview.population?.toLocaleString()}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between border-b border-border pb-1.5">
                        <dt className="text-muted-foreground">Census Growth (2020–24)</dt>
                        <dd className="font-medium tabular-nums text-primary">
                          {overview.population_growth !== null
                            ? `${overview.population_growth > 0 ? "+" : ""}${overview.population_growth}%`
                            : "—"}
                        </dd>
                      </div>
                      <div className="flex items-center justify-between">
                        <dt className="text-muted-foreground">Population Density</dt>
                        <dd className="font-medium tabular-nums text-foreground">
                          {overview.population_density !== null
                            ? `${overview.population_density.toLocaleString()}/km²`
                            : "—"}
                        </dd>
                      </div>
                    </>
                  )}
                </dl>

                {geo.selectedRegionCode && (
                  <Link
                    href={`/analysis?region=${encodeURIComponent(geo.selectedRegionCode)}`}
                    className="inline-flex h-8 w-full items-center justify-center gap-1.5 rounded-lg bg-primary px-3 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary/90"
                  >
                    Open {overview.name} in Analysis
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                )}
              </div>
            ) : null}
          </section>

          {/* Top 5 Regions Visual Ranking */}
          <section className="flex-1 rounded-xl border border-border bg-card p-5 text-card-foreground shadow-xs">
            <div className="mb-3 flex items-center justify-between gap-2">
              <h2 className="text-sm font-semibold tracking-tight text-foreground">
                Top 5 Regions — {choropleth?.label ?? "Loading..."}
              </h2>
            </div>

            {topRegions.length > 0 ? (
              <div className="space-y-3">
                {topRegions.map((item, idx) => {
                  const pct = Math.max(8, Math.round((item.value / topMax) * 100));
                  return (
                    <button
                      key={item.psgc_code}
                      type="button"
                      onClick={() => handleMapRegionClick(item.psgc_code)}
                      className="block w-full text-left group"
                    >
                      <div className="mb-1 flex items-center justify-between gap-2 text-xs">
                        <span className="truncate font-medium text-foreground group-hover:text-primary">
                          {idx + 1}. {item.name}
                        </span>
                        <span className="shrink-0 font-mono tabular-nums text-muted-foreground">
                          {item.formatted_value}
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-secondary/70">
                        <div
                          className="h-full rounded-full bg-primary transition-all duration-300"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </button>
                  );
                })}
              </div>
            ) : (
              <div className="space-y-3">
                {Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="space-y-1.5">
                    <div className="flex justify-between">
                      <Skeleton className="h-3 w-36" />
                      <Skeleton className="h-3 w-16" />
                    </div>
                    <Skeleton className="h-2 w-full rounded-full" />
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>

      {/* 5. Recent Activities */}
      <section className="rounded-xl border border-border bg-card p-5 text-card-foreground shadow-xs">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold tracking-tight text-foreground">
              Recent Activities
            </h2>
            <p className="text-xs text-muted-foreground">
              Latest regional analysis and prediction records stored in
              Supabase PostgreSQL.
            </p>
          </div>
          <Activity className="h-4 w-4 text-primary" />
        </div>

        {summaryLoading ? (
          <TableSkeleton rows={3} />
        ) : summary && summary.recent_activities.length > 0 ? (
          <div className="divide-y divide-border rounded-lg border border-border">
            {summary.recent_activities.map((item) => (
              <div
                key={`${item.activity_type}-${item.id}`}
                className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-sm"
              >
                <div className="flex items-center gap-3">
                  <span className="rounded-md bg-secondary px-2 py-0.5 text-xs font-medium capitalize text-foreground">
                    {item.activity_type}
                  </span>
                  <div>
                    <p className="font-medium text-foreground">{item.title}</p>
                    <p className="text-xs text-muted-foreground">
                      {item.location_name}
                      {item.region_psgc_code
                        ? ` (PSGC ${item.region_psgc_code})`
                        : ""}
                    </p>
                  </div>
                </div>
                <span className="text-xs text-muted-foreground">
                  {new Date(item.created_at).toLocaleDateString()}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            icon={Activity}
            title="No Recent Activities Yet"
            description="Completed geographic analyses and regional predictions will appear here as they are run."
            action={
              <div className="flex flex-wrap justify-center gap-2">
                <Link
                  href="/analysis"
                  className="inline-flex h-8 items-center rounded-md bg-primary px-3 text-xs font-medium text-primary-foreground hover:bg-primary/90"
                >
                  Start Analysis
                </Link>
                <Link
                  href="/prediction"
                  className="inline-flex h-8 items-center rounded-md border border-border bg-secondary px-3 text-xs font-medium text-foreground hover:bg-secondary/80"
                >
                  Open Prediction
                </Link>
              </div>
            }
          />
        )}
      </section>
    </div>
  );
}
