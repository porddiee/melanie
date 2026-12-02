"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError } from "@/lib/api-client";
import { dashboardService } from "@/services/dashboardService";
import type { DashboardSummaryResponse } from "@/types/dashboard";

interface DashboardSummaryState {
  data: DashboardSummaryResponse | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
}

function formatError(err: unknown): string {
  if (err instanceof ApiClientError) {
    return `${err.code}: ${err.message}`;
  }
  return "Unable to load dashboard summary from the backend.";
}

export function useDashboardSummary(regionCode?: string): DashboardSummaryState {
  const targetKey = regionCode || "ALL";
  const [state, setState] = useState<{
    key: string;
    data: DashboardSummaryResponse | null;
    error: string | null;
  }>({
    key: "",
    data: null,
    error: null,
  });

  const loading = state.key !== targetKey;

  const refresh = useCallback(async () => {
    try {
      const summary = await dashboardService.getSummary(regionCode || undefined);
      setState({ key: targetKey, data: summary, error: null });
    } catch (err) {
      setState({ key: targetKey, data: null, error: formatError(err) });
    }
  }, [regionCode, targetKey]);

  useEffect(() => {
    let active = true;

    dashboardService
      .getSummary(regionCode || undefined)
      .then((summary) => {
        if (!active) return;
        setState({ key: targetKey, data: summary, error: null });
      })
      .catch((err) => {
        if (!active) return;
        setState({ key: targetKey, data: null, error: formatError(err) });
      });

    return () => {
      active = false;
    };
  }, [regionCode, targetKey]);

  return {
    data: state.data,
    loading,
    error: state.error,
    refresh,
  };
}
