"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  BarChart3,
  FileText,
  Play,
} from "lucide-react";
import {
  HistoricalLineChart,
  RegionalComparisonBarChart,
} from "@/components/analysis/AnalysisCharts";
import { ChartCard } from "@/components/common/ChartCard";
import { DataTable, type DataTableColumn } from "@/components/common/DataTable";
import { EmptyState } from "@/components/common/EmptyState";
import { FilterPanel } from "@/components/common/FilterPanel";
import { MapCard } from "@/components/common/MapCard";
import {
  ChartSkeleton,
  MapSkeleton,
  Skeleton,
  StatCardSkeleton,
  SummaryCardSkeleton,
} from "@/components/common/Skeleton";
import { StatisticCard } from "@/components/common/StatisticCard";
import { Button } from "@/components/ui/button";
import { usePhilippinesGeo } from "@/hooks/usePhilippinesGeo";
import { ApiClientError } from "@/lib/api-client";
import { analysisService } from "@/services/analysisService";
import type {
  AnalysisResponse,
  HistoricalPoint,
} from "@/types/analysis";
import { DATASET_CATEGORIES, type DatasetCategory } from "@/types/datasets";

const HISTORY_COLUMNS: DataTableColumn<HistoricalPoint>[] = [
  { key: "year", header: "Year", render: (r) => r.year },
  {
    key: "value",
    header: "Observed Value",
    align: "right",
    render: (r) => (
      <span className="font-mono text-xs font-medium">
        {r.value.toLocaleString()} {r.unit}
      </span>
    ),
  },
];

function AnalysisContent() {
  const searchParams = useSearchParams();
  const initialRegion = searchParams.get("region") ?? "";
  const geo = usePhilippinesGeo(initialRegion);

  const [category, setCategory] = useState<DatasetCategory>(
    DATASET_CATEGORIES[0]
  );
  const [optionsState, setOptionsState] = useState<{
    key: string;
    indicators: string[];
  }>({ key: "", indicators: [] });
  const [indicatorName, setIndicatorName] = useState<string>("");
  const [startYear, setStartYear] = useState<string>("");
  const [endYear, setEndYear] = useState<string>("");

  const [resultState, setResultState] = useState<{
    key: string;
    data: AnalysisResponse | null;
  }>({ key: "", data: null });
  const [running, setRunning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const targetPsgc =
    geo.selectedMunicipalityCode ||
    geo.selectedProvinceCode ||
    geo.selectedRegionCode ||
    "0000000000";

  const loadingOptions = optionsState.key !== category;
  const indicators = optionsState.indicators;
  const currentRunKey = `${targetPsgc}:${category}:${indicatorName}:${startYear}:${endYear}`;
  const isFetchingResult =
    running ||
    loadingOptions ||
    (Boolean(indicatorName) && resultState.key !== currentRunKey && !error);
  const result = resultState.data;

  // Load category options when category changes
  useEffect(() => {
    let active = true;
    analysisService
      .getOptions(category)
      .then((opts) => {
        if (!active) return;
        setOptionsState({ key: category, indicators: opts.indicators });
        setIndicatorName(opts.indicators[0] ?? "");
        setStartYear(opts.min_year ? String(opts.min_year) : "");
        setEndYear(opts.max_year ? String(opts.max_year) : "");
      })
      .catch((err) => {
        if (!active) return;
        setOptionsState({ key: category, indicators: [] });
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load analysis options."
        );
      });

    return () => {
      active = false;
    };
  }, [category]);

  const executeAnalysis = useCallback(
    async (
      psgc: string,
      cat: DatasetCategory,
      ind?: string,
      sYr?: string,
      eYr?: string
    ) => {
      const key = `${psgc}:${cat}:${ind || ""}:${sYr || ""}:${eYr || ""}`;
      setRunning(true);
      setError(null);
      try {
        const res = await analysisService.run({
          psgc_code: psgc,
          category: cat,
          indicator_name: ind || undefined,
          start_year: sYr ? Number(sYr) : undefined,
          end_year: eYr ? Number(eYr) : undefined,
        });
        setResultState({ key, data: res });
      } catch (err) {
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to generate geographic analysis."
        );
      } finally {
        setRunning(false);
      }
    },
    []
  );

  // Run initial / reactive analysis once indicator options are ready
  useEffect(() => {
    if (!indicatorName || loadingOptions) return;
    let active = true;
    analysisService
      .run({
        psgc_code: targetPsgc,
        category,
        indicator_name: indicatorName,
        start_year: startYear ? Number(startYear) : undefined,
        end_year: endYear ? Number(endYear) : undefined,
      })
      .then((res) => {
        if (active) {
          setResultState({ key: currentRunKey, data: res });
          setError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof ApiClientError
              ? err.message
              : "Failed to generate geographic analysis."
          );
        }
      });

    return () => {
      active = false;
    };
  }, [
    targetPsgc,
    category,
    indicatorName,
    startYear,
    endYear,
    loadingOptions,
    currentRunKey,
  ]);

  return (
    <div className="space-y-6">
      <FilterPanel
        geo={geo}
        extraFilters={
          <div className="grid w-full gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="flex flex-col gap-1">
              <label
                htmlFor="analysis-category"
                className="text-xs font-medium text-muted-foreground"
              >
                Analysis Category
              </label>
              <select
                id="analysis-category"
                value={category}
                onChange={(e) => setCategory(e.target.value as DatasetCategory)}
                className="h-9 rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none"
              >
                {DATASET_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-col gap-1">
              <label
                htmlFor="analysis-indicator"
                className="text-xs font-medium text-muted-foreground"
              >
                Indicator
              </label>
              {loadingOptions ? (
                <Skeleton className="h-9 w-full rounded-md" />
              ) : (
                <select
                  id="analysis-indicator"
                  value={indicatorName}
                  onChange={(e) => setIndicatorName(e.target.value)}
                  disabled={indicators.length === 0}
                  className="h-9 rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none disabled:opacity-60"
                >
                  {indicators.length === 0 ? (
                    <option value="">No indicators available</option>
                  ) : (
                    indicators.map((ind) => (
                      <option key={ind} value={ind}>
                        {ind}
                      </option>
                    ))
                  )}
                </select>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div className="flex flex-col gap-1">
                <label
                  htmlFor="start-year"
                  className="text-xs font-medium text-muted-foreground"
                >
                  From Year
                </label>
                {loadingOptions ? (
                  <Skeleton className="h-9 w-full rounded-md" />
                ) : (
                  <input
                    id="start-year"
                    type="number"
                    value={startYear}
                    onChange={(e) => setStartYear(e.target.value)}
                    className="h-9 rounded-md border border-input bg-card px-2.5 text-sm text-foreground focus:border-ring focus:outline-none"
                  />
                )}
              </div>
              <div className="flex flex-col gap-1">
                <label
                  htmlFor="end-year"
                  className="text-xs font-medium text-muted-foreground"
                >
                  To Year
                </label>
                {loadingOptions ? (
                  <Skeleton className="h-9 w-full rounded-md" />
                ) : (
                  <input
                    id="end-year"
                    type="number"
                    value={endYear}
                    onChange={(e) => setEndYear(e.target.value)}
                    className="h-9 rounded-md border border-input bg-card px-2.5 text-sm text-foreground focus:border-ring focus:outline-none"
                  />
                )}
              </div>
            </div>

            <div className="flex items-end">
              <Button
                className="w-full"
                disabled={running || !indicatorName}
                onClick={() =>
                  void executeAnalysis(
                    targetPsgc,
                    category,
                    indicatorName,
                    startYear,
                    endYear
                  )
                }
              >
                <Play className="mr-1.5 h-3.5 w-3.5" />
                {running ? "Analyzing..." : "Generate Analysis"}
              </Button>
            </div>
          </div>
        }
      />

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-xl border border-destructive/30 bg-destructive/5 px-4 py-3 text-sm text-destructive"
        >
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {isFetchingResult ? (
        <div className="space-y-6" aria-label="Loading analysis results">
          <SummaryCardSkeleton />
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
          </div>
          <div className="grid gap-6 lg:grid-cols-2">
            <MapSkeleton heightClass="h-[360px]" />
            <ChartSkeleton />
          </div>
        </div>
      ) : result ? (
        <>
          {/* Analysis Summary & Provenance */}
          <section className="rounded-xl border border-border bg-card p-5 shadow-xs">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-primary" />
                <h2 className="text-base font-semibold text-foreground">
                  Analysis Summary — {result.location.name}
                </h2>
              </div>

              {result.data_sources.map((src) => (
                <span
                  key={src.name}
                  className="rounded-md bg-secondary px-2.5 py-1 text-xs font-medium text-foreground"
                >
                  {src.source}
                  {src.is_demonstration ? " • Demonstration" : " • Official"}
                </span>
              ))}
            </div>

            <p className="mt-3 text-sm leading-relaxed text-foreground">
              {result.summary}
            </p>

            <div className="mt-3 flex flex-wrap gap-4 text-xs text-muted-foreground">
              <span>
                PSGC:{" "}
                <strong className="font-mono text-primary">
                  {result.location.psgc_code}
                </strong>
              </span>
              <span>
                Category: <strong className="text-foreground">{result.category}</strong>
              </span>
              {result.indicator_name && (
                <span>
                  Indicator:{" "}
                  <strong className="text-foreground">
                    {result.indicator_name}
                  </strong>
                </span>
              )}
            </div>
          </section>

          {result.has_data ? (
            <>
              {/* Computed Statistics Cards */}
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {result.stats.map((stat) => (
                  <StatisticCard
                    key={stat.label}
                    title={stat.label}
                    value={stat.value}
                    subtitle={stat.note || stat.unit}
                    badge={stat.unit || undefined}
                  />
                ))}
              </div>

              {/* Map & Historical Trend */}
              <div className="grid gap-6 lg:grid-cols-2">
                <MapCard
                  title="Geographic Context"
                  description={`Selected location: ${result.location.name} (PSGC ${result.location.psgc_code}).`}
                  geo={geo}
                  heightClassName="h-[360px]"
                />

                <ChartCard
                  title={`Historical Trend: ${result.indicator_name}`}
                  description={`${result.start_year}–${result.end_year} observed values (${result.unit || "units"}).`}
                >
                  <HistoricalLineChart
                    data={result.historical_series}
                    indicatorName={result.indicator_name}
                    unit={result.unit}
                  />
                </ChartCard>
              </div>

              {/* Regional Comparison & Historical Table */}
              <div className="grid gap-6 lg:grid-cols-3">
                <ChartCard
                  className="lg:col-span-2"
                  title="Regional Comparison"
                  description={`Comparison across peer locations in ${result.end_year}. Selected location is highlighted in Forest Green.`}
                >
                  {result.regional_comparisons.length > 0 ? (
                    <RegionalComparisonBarChart
                      data={result.regional_comparisons}
                      indicatorName={result.indicator_name}
                      unit={result.unit}
                    />
                  ) : (
                    <EmptyState
                      title="No peer comparison data"
                      description="Peer records for the selected year were not found."
                    />
                  )}
                </ChartCard>

                <section className="rounded-xl border border-border bg-card p-5 shadow-xs">
                  <h2 className="mb-3 text-base font-semibold text-foreground">
                    Historical Values
                  </h2>
                  <DataTable
                    columns={HISTORY_COLUMNS}
                    data={result.historical_series}
                    getRowKey={(r) => String(r.year)}
                  />
                </section>
              </div>
            </>
          ) : (
            <div className="grid gap-6 lg:grid-cols-2">
              <MapCard
                title="Geographic Context"
                description={`Selected location: ${result.location.name} (PSGC ${result.location.psgc_code}).`}
                geo={geo}
                heightClassName="h-[340px]"
              />
              <EmptyState
                icon={BarChart3}
                title="No Indicator Data for Selected Scope"
                description={result.summary}
              />
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}

export default function AnalysisPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-6">
          <SummaryCardSkeleton />
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
          </div>
        </div>
      }
    >
      <AnalysisContent />
    </Suspense>
  );
}
