"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiClientError } from "@/lib/api-client";
import { healthService } from "@/services/healthService";
import type { ReadinessResponse } from "@/types/api";

interface BackendHealthState {
  data: ReadinessResponse | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
}

function formatError(err: unknown): string {
  if (err instanceof ApiClientError) {
    return `${err.code}: ${err.message}`;
  }
  return "Failed to verify backend status.";
}

export function useBackendHealth(): BackendHealthState {
  const [data, setData] = useState<ReadinessResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const readiness = await healthService.getReadiness();
      setData(readiness);
    } catch (err) {
      setError(formatError(err));
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    healthService
      .getReadiness()
      .then((readiness) => {
        if (!active) return;
        setData(readiness);
        setError(null);
      })
      .catch((err) => {
        if (!active) return;
        setError(formatError(err));
        setData(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  return { data, loading, error, refresh };
}
