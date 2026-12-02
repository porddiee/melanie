import { BackendStatusCard } from "@/components/common/BackendStatusCard";
import { PHILIPPINES_CENTER, PHILIPPINES_DEFAULT_ZOOM } from "@/lib/philippines";

export default function SettingsPage() {
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <BackendStatusCard />

      <section className="rounded-xl border border-border bg-card p-6 text-card-foreground shadow-xs">
        <h2 className="text-lg font-semibold tracking-tight text-foreground">
          Platform & Map Defaults
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Baseline geographic configuration for the Philippines workspace.
        </p>

        <dl className="mt-5 space-y-3 text-sm">
          <div className="flex items-center justify-between border-b border-border pb-2.5">
            <dt className="text-muted-foreground">Geographic Focus</dt>
            <dd className="font-medium text-foreground">Philippines (18 Regions)</dd>
          </div>
          <div className="flex items-center justify-between border-b border-border pb-2.5">
            <dt className="text-muted-foreground">Default Map Center</dt>
            <dd className="font-mono text-xs text-foreground">
              {PHILIPPINES_CENTER[0]}°N, {PHILIPPINES_CENTER[1]}°E
            </dd>
          </div>
          <div className="flex items-center justify-between border-b border-border pb-2.5">
            <dt className="text-muted-foreground">Default Zoom</dt>
            <dd className="font-mono text-xs text-foreground">
              Level {PHILIPPINES_DEFAULT_ZOOM}
            </dd>
          </div>
          <div className="flex items-center justify-between">
            <dt className="text-muted-foreground">User Profile</dt>
            <dd className="rounded-md bg-secondary px-2.5 py-0.5 text-xs font-medium text-foreground">
              Research Analyst (Placeholder)
            </dd>
          </div>
        </dl>
      </section>
    </div>
  );
}
