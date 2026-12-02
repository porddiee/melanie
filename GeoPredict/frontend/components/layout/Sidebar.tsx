"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Database,
  LayoutDashboard,
  MapPin,
  Settings,
  TrendingUp,
  X,
} from "lucide-react";
import { NAV_ITEMS, type NavItem } from "@/lib/navigation";
import { cn } from "@/lib/utils";

interface SidebarProps {
  collapsed: boolean;
  pinnedOpen: boolean;
  onTogglePin: () => void;
  onMouseEnter: () => void;
  onMouseLeave: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const ICONS: Record<NavItem["iconName"], typeof LayoutDashboard> = {
  dashboard: LayoutDashboard,
  analysis: BarChart3,
  prediction: TrendingUp,
  datasets: Database,
  settings: Settings,
};

export function Sidebar({
  collapsed,
  pinnedOpen,
  onTogglePin,
  onMouseEnter,
  onMouseLeave,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const pathname = usePathname();

  const renderNavLinks = (isCollapsed: boolean) => (
    <nav aria-label="Primary Navigation" className="flex-1 space-y-1 px-3 py-4">
      {NAV_ITEMS.map((item) => {
        const Icon = ICONS[item.iconName];
        const isActive =
          item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);

        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onCloseMobile}
            title={isCollapsed ? item.label : undefined}
            className={cn(
              "group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
              isActive
                ? "bg-primary text-primary-foreground shadow-xs"
                : "text-sidebar-foreground hover:bg-secondary/70 hover:text-foreground",
              isCollapsed && "justify-center px-2"
            )}
          >
            <Icon
              className={cn(
                "h-4 w-4 shrink-0",
                isActive
                  ? "text-primary-foreground"
                  : "text-muted-foreground group-hover:text-foreground"
              )}
            />
            {!isCollapsed && <span className="truncate">{item.label}</span>}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-foreground/30 backdrop-blur-[1px] lg:hidden"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}

      {/* Mobile drawer */}
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-sidebar-border bg-sidebar transition-transform duration-200 lg:hidden",
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex h-16 items-center justify-between border-b border-sidebar-border px-4">
          <Link href="/" onClick={onCloseMobile} className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <MapPin className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <span className="block text-sm font-semibold tracking-tight text-foreground">
                GeoPredict
              </span>
              <span className="block text-[11px] text-muted-foreground">
                Philippines GIS
              </span>
            </div>
          </Link>
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {renderNavLinks(false)}

        <div className="border-t border-sidebar-border p-4">
          <p className="text-xs font-medium text-foreground">GeoPredict</p>
          <p className="mt-0.5 text-[11px] text-muted-foreground">
            Understand Regions. Predict Development.
          </p>
        </div>
      </aside>

      {/* Desktop auto-expand/collapse sidebar */}
      <aside
        onMouseEnter={onMouseEnter}
        onMouseLeave={onMouseLeave}
        className={cn(
          "hidden shrink-0 flex-col border-r border-sidebar-border bg-sidebar transition-[width] duration-200 lg:flex",
          collapsed ? "w-16" : "w-64"
        )}
      >
        <div
          className={cn(
            "flex h-16 items-center border-b border-sidebar-border px-3",
            collapsed ? "justify-center" : "justify-between px-4"
          )}
        >
          <Link href="/" className="flex items-center gap-2.5 overflow-hidden">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <MapPin className="h-5 w-5" />
            </div>
            {!collapsed && (
              <div className="min-w-0 leading-tight">
                <span className="block truncate text-sm font-semibold tracking-tight text-foreground">
                  GeoPredict
                </span>
                <span className="block truncate text-[11px] text-muted-foreground">
                  Philippines GIS
                </span>
              </div>
            )}
          </Link>

          {!collapsed && (
            <button
              type="button"
              onClick={onTogglePin}
              aria-label={pinnedOpen ? "Unpin sidebar" : "Pin sidebar open"}
              title={pinnedOpen ? "Unpin sidebar (auto-collapse)" : "Pin sidebar open"}
              className="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              {pinnedOpen ? (
                <ChevronLeft className="h-4 w-4" />
              ) : (
                <ChevronRight className="h-4 w-4" />
              )}
            </button>
          )}
        </div>

        {renderNavLinks(collapsed)}

        <div className="border-t border-sidebar-border p-3">
          {collapsed ? (
            <button
              type="button"
              onClick={onTogglePin}
              aria-label="Pin sidebar open"
              className="flex w-full items-center justify-center rounded-md p-2 text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          ) : (
            <div className="rounded-lg bg-secondary/50 px-3 py-2.5">
              <p className="text-xs font-medium text-foreground">
                Understand Regions.
              </p>
              <p className="text-[11px] text-muted-foreground">
                Predict Development.
              </p>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}
