"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Cpu,
  Play,
  TrendingUp,
} from "lucide-react";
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
import { PredictionChart } from "@/components/prediction/PredictionChart";
import { Button } from "@/components/ui/button";
import { usePhilippinesGeo } from "@/hooks/usePhilippinesGeo";
import { ApiClientError } from "@/lib/api-client";
import { predictionService } from "@/services/predictionService";
import type { HistoricalPoint } from "@/types/analysis";
import { DATASET_CATEGORIES, type DatasetCategory } from "@/types/datasets";
import type {
  HorizonYears,
  PredictedPoint,
  PredictionResponse,
} from "@/types/prediction";

const HISTORICAL_COLUMNS: DataTableColumn<HistoricalPoint>[] = [
  { key: "year", header: "Year", render: (r) => r.year },
  {
    key: "value",
    header: "Historical Value",
    align: "right",
    render: (r) => (
      <span className="font-mono text-xs font-medium">
        {r.value.toLocaleString()} {r.unit}
      </span>
    ),
  },
];

const PREDICTED_COLUMNS: DataTableColumn<PredictedPoint>[] = [
  {
    key: "year",
    header: "Year (Est.)",
    render: (r) => (
      <span className="font-medium text-foreground">{r.year}</span>
    ),
  },
  {
    key: "predicted_value",
    header: "Estimated Value",
    align: "right",
    render: (r) => (
      <span className="font-mono text-xs font-semibold text-primary">
        {r.predicted_value.toLocaleString()} {r.unit}
      </span>
    ),
  },
  {
    key: "growth",
    header: "Est. Change",
    align: "right",
    render: (r) => (
      <span className="font-mono text-xs text-muted-foreground">
        {r.estimated_growth_pct !== null
          ? `${r.estimated_growth_pct > 0 ? "+" : ""}${r.estimated_growth_pct}%`
          : "—"}
      </span>
    ),
  },
];

export default function PredictionPage() {
  const geo = usePhilippinesGeo("");
  const [category, setCategory] = useState<DatasetCategory>(
    DATASET_CATEGORIES[0]
  );
  const [optionsState, setOptionsState] = useState<{
    key: string;
    indicators: string[];
  }>({ key: "", indicators: [] });
  const [indicatorName, setIndicatorName] = useState<string>("");
  const [horizonYears, setHorizonYears] = useState<HorizonYears>(5);

  const [resultState, setResultState] = useState<{
    key: string;
    data: PredictionResponse | null;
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
  const currentRunKey = `${targetPsgc}:${category}:${indicatorName}:${horizonYears}`;
  const isFetchingResult =
    running ||
    loadingOptions ||
    (Boolean(indicatorName) && resultState.key !== currentRunKey && !error);
  const result = resultState.data;

  useEffect(() => {
    let active = true;
    predictionService
      .getOptions(category)
      .then((opts) => {
        if (!active) return;
        setOptionsState({ key: category, indicators: opts.indicators });
        setIndicatorName(opts.indicators[0] ?? "");
      })
      .catch((err) => {
        if (!active) return;
        setOptionsState({ key: category, indicators: [] });
        setError(
          err instanceof ApiClientError
            ? err.message
            : "Failed to load prediction options."
        );
      });

    return () => {
      active = false;
    };
  }, [category]);

  const handleGenerate = useCallback(async () => {
    setRunning(true);
    setError(null);
    try {
      const res = await predictionService.run({
        psgc_code: targetPsgc,
        category,
        indicator_name: indicatorName || undefined,
        horizon_years: horizonYears,
      });
      setResultState({ key: currentRunKey, data: res });
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to generate prediction."
      );
    } finally {
      setRunning(false);
    }
  }, [targetPsgc, category, indicatorName, horizonYears, currentRunKey]);

  // Run initial / reactive prediction once indicator options load
  useEffect(() => {
    if (!indicatorName || loadingOptions) return;
    let active = true;
    predictionService
      .run({
        psgc_code: targetPsgc,
        category,
        indicator_name: indicatorName,
        horizon_years: horizonYears,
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
              : "Failed to generate prediction."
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
    horizonYears,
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
                htmlFor="prediction-category"
                className="text-xs font-medium text-muted-foreground"
              >
                Prediction Category
              </label>
              <select
                id="prediction-category"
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
                htmlFor="prediction-indicator"
                className="text-xs font-medium text-muted-foreground"
              >
                Indicator
              </label>
              {loadingOptions ? (
                <Skeleton className="h-9 w-full rounded-md" />
              ) : (
                <select
                  id="prediction-indicator"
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

            <div className="flex flex-col gap-1">
              <label
                htmlFor="horizon-select"
                className="text-xs font-medium text-muted-foreground"
              >
                Prediction Period
              </label>
              <select
                id="horizon-select"
                value={horizonYears}
                onChange={(e) =>
                  setHorizonYears(Number(e.target.value) as HorizonYears)
                }
                className="h-9 rounded-md border border-input bg-card px-3 text-sm text-foreground focus:border-ring focus:outline-none"
              >
                <option value={1}>1 Year</option>
                <option value={3}>3 Years</option>
                <option value={5}>5 Years</option>
                <option value={10}>10 Years</option>
              </select>
            </div>

            <div className="flex items-end">
              <Button
                className="w-full"
                disabled={running || !indicatorName}
                onClick={() => void handleGenerate()}
              >
                <Play className="mr-1.5 h-3.5 w-3.5" />
                {running ? "Training Model..." : "Generate Prediction"}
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
        <div className="space-y-6" aria-label="Loading prediction results">
          <SummaryCardSkeleton />
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
            <StatCardSkeleton />
          </div>
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <ChartSkeleton heightClass="h-80" />
            </div>
            <MapSkeleton heightClass="h-[320px]" />
          </div>
        </div>
      ) : result ? (
        <>
          {/* Summary & Provenance */}
          <section className="rounded-xl border border-border bg-card p-5 shadow-xs">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-primary" />
                <h2 className="text-base font-semibold text-foreground">
                  Prediction Summary — {result.location.name}
                </h2>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-md bg-primary/10 px-2.5 py-1 text-xs font-medium text-primary">
                  {result.model_name}
                </span>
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
            </div>

            <p className="mt-3 text-sm leading-relaxed text-foreground">
              {result.summary}
            </p>
          </section>

          {result.can_predict && result.metrics ? (
            <>
              {/* Model Evaluation Metrics */}
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <StatisticCard
                  title="MAE (Walk-Forward)"
                  value={result.metrics.mae.toLocaleString()}
                  subtitle={result.unit || "units"}
                  icon={Cpu}
                />
                <StatisticCard
                  title="RMSE (Walk-Forward)"
                  value={result.metrics.rmse.toLocaleString()}
                  subtitle={result.unit || "units"}
                />
                <StatisticCard
                  title="R² Score"
                  value={
                    result.metrics.r2 !== null
                      ? result.metrics.r2.toFixed(4)
                      : "N/A"
                  }
                  subtitle={`${result.metrics.training_points} historical points`}
                />
                <StatisticCard
                  title="Forecast Horizon"
                  value={`${result.horizon_years} Years`}
                  subtitle={result.metrics.validation_method}
                  badge="Estimate"
                />
              </div>

              {/* Historical vs Predicted Graph + Map */}
              <div className="grid gap-6 lg:grid-cols-3">
                <ChartCard
                  className="lg:col-span-2"
                  title={`Historical vs Predicted: ${result.indicator_name}`}
                  description="Solid line shows observed historical values; dashed line shows statistical estimates."
                  badge="Estimate"
                >
                  <PredictionChart
                    historical={result.historical_series}
                    predicted={result.predicted_series}
                    unit={result.unit}
                  />
                </ChartCard>

                <MapCard
                  title="Target Location"
                  description={`${result.location.name} (PSGC ${result.location.psgc_code})`}
                  geo={geo}
                  heightClassName="h-[320px]"
                />
              </div>

              {/* Visually Distinct Historical vs Predicted Tables */}
              <div className="grid gap-6 lg:grid-cols-2">
                <section className="rounded-xl border border-border bg-card p-5 shadow-xs">
                  <div className="mb-3 flex items-center justify-between">
                    <h2 className="text-base font-semibold text-foreground">
                      Historical Observed Data
                    </h2>
                    <span className="rounded-md bg-muted px-2 py-0.5 text-xs font-medium text-foreground">
                      Observed
                    </span>
                  </div>
                  <DataTable
                    columns={HISTORICAL_COLUMNS}
                    data={result.historical_series}
                    getRowKey={(r) => String(r.year)}
                  />
                </section>

                <section className="rounded-xl border border-primary/30 bg-secondary/25 p-5 shadow-xs">
                  <div className="mb-3 flex items-center justify-between">
                    <h2 className="text-base font-semibold text-foreground">
                      Predicted Future Values
                    </h2>
                    <span className="rounded-md bg-primary px-2 py-0.5 text-xs font-medium text-primary-foreground">
                      Statistical Estimate
                    </span>
                  </div>
                  <DataTable
                    columns={PREDICTED_COLUMNS}
                    data={result.predicted_series}
                    getRowKey={(r) => String(r.year)}
                  />
                </section>
              </div>
            </>
          ) : (
            <EmptyState
              icon={AlertTriangle}
              title="Prediction Disabled for Selected Data"
              description={result.summary}
            />
          )}

          {/* Limitations & Disclaimers */}
          <section className="rounded-xl border border-border bg-card p-5 shadow-xs">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-primary" />
              <h2 className="text-sm font-semibold text-foreground">
                Model Limitations & Scope Notes
              </h2>
            </div>
            <ul className="mt-2.5 list-disc space-y-1 pl-5 text-xs text-muted-foreground">
              {result.limitations.map((lim, idx) => (
                <li key={idx}>{lim}</li>
              ))}
            </ul>
          </section>
        </>
      ) : null}
    </div>
  );
}
