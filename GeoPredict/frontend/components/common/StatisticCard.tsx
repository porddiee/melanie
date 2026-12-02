import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface StatisticCardProps {
  title: string;
  value: string;
  subtitle?: string;
  badge?: string;
  icon?: LucideIcon;
  className?: string;
}

export function StatisticCard({
  title,
  value,
  subtitle,
  badge,
  icon: Icon,
  className,
}: StatisticCardProps) {
  return (
    <div
      className={cn(
        "rounded-xl border border-border bg-card p-5 text-card-foreground shadow-xs transition-shadow hover:shadow-sm",
        className
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            {title}
          </p>
          <p className="mt-2 text-2xl font-semibold tracking-tight tabular-nums text-foreground">
            {value}
          </p>
        </div>
        {Icon && (
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-secondary/70 text-primary">
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>

      {(subtitle || badge) && (
        <div className="mt-3 flex items-center justify-between gap-2 text-xs">
          {subtitle && <span className="text-muted-foreground">{subtitle}</span>}
          {badge && (
            <span className="inline-flex items-center rounded-md bg-secondary px-2 py-0.5 text-[11px] font-medium text-foreground">
              {badge}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
