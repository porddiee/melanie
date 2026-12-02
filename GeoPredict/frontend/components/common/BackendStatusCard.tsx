"use client";

import { AlertCircle, CheckCircle2, RefreshCw } from "lucide-react";
import { Skeleton } from "@/components/common/Skeleton";
import { Button } from "@/components/ui/button";
import { useBackendHealth } from "@/hooks/useBackendHealth";

export function BackendStatusCard() {
  const { data, loading, error, refresh } = useBackendHealth();

  return (
    <section className="w-full max-w-xl rounded-xl border bg-card p-6 text-card-foreground shadow-sm">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold tracking-tight">
            Backend API Connection
          </h2>
          <p className="text-sm text-muted-foreground">
            Verifies FastAPI health and data science runtime readiness.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void refresh()}
          disabled={loading}
        >
          <RefreshCw className={`mr-2 h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>

      <div className="mt-5 rounded-lg border bg-muted/40 p-4 text-sm">
        {loading ? (
          <div className="space-y-3" aria-label="Checking backend status">
            <Skeleton className="h-4 w-48" />
            <div className="grid grid-cols-2 gap-2">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          </div>
        ) : error ? (
          <div className="flex items-start gap-2.5 text-destructive">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <div>
              <p className="font-medium">Backend unreachable</p>
              <p className="mt-1 text-xs opacity-90">{error}</p>
            </div>
          </div>
        ) : data ? (
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span className="font-medium">
                {data.service} v{data.version} ({data.status})
              </span>
            </div>
            <dl className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
              <div>
                <dt className="font-medium text-foreground">Pandas</dt>
                <dd>{data.checks.ml_stack.pandas}</dd>
              </div>
              <div>
                <dt className="font-medium text-foreground">NumPy</dt>
                <dd>{data.checks.ml_stack.numpy}</dd>
              </div>
              <div>
                <dt className="font-medium text-foreground">Scikit-learn</dt>
                <dd>{data.checks.ml_stack.scikit_learn}</dd>
              </div>
              <div>
                <dt className="font-medium text-foreground">Database Config</dt>
                <dd>{data.checks.database.status}</dd>
              </div>
            </dl>
          </div>
        ) : null}
      </div>
    </section>
  );
}
