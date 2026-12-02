import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface ChartCardProps {
  title: string;
  description?: string;
  badge?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function ChartCard({
  title,
  description,
  badge,
  action,
  children,
  className,
}: ChartCardProps) {
  return (
    <section
      className={cn(
        "flex flex-col rounded-xl border border-border bg-card p-5 text-card-foreground shadow-xs",
        className
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-semibold tracking-tight text-foreground">
              {title}
            </h2>
            {badge && (
              <span className="rounded-md bg-secondary px-2 py-0.5 text-[11px] font-medium text-foreground">
                {badge}
              </span>
            )}
          </div>
          {description && (
            <p className="mt-1 text-xs text-muted-foreground">{description}</p>
          )}
        </div>
        {action}
      </div>

      <div className="mt-4 flex-1">{children}</div>
    </section>
  );
}
