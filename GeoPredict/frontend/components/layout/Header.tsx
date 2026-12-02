"use client";

import { ChevronRight, Menu, User } from "lucide-react";
import Link from "next/link";

interface HeaderProps {
  title: string;
  subtitle?: string;
  onOpenMobileMenu: () => void;
}

export function Header({ title, subtitle, onOpenMobileMenu }: HeaderProps) {
  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center justify-between border-b border-border bg-card px-4 sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="rounded-md p-2 text-muted-foreground hover:bg-muted hover:text-foreground lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div>
          <nav
            aria-label="Breadcrumb"
            className="flex items-center gap-1.5 text-xs text-muted-foreground"
          >
            <Link href="/" className="hover:text-foreground">
              GeoPredict
            </Link>
            <ChevronRight className="h-3.5 w-3.5" />
            <span className="font-medium text-foreground">{title}</span>
          </nav>
          <div className="flex items-baseline gap-3">
            <h1 className="text-base font-semibold tracking-tight text-foreground sm:text-lg">
              {title}
            </h1>
            {subtitle && (
              <span className="hidden text-xs text-muted-foreground md:inline">
                {subtitle}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* User profile placeholder */}
      <div className="flex items-center gap-3">
        <div className="hidden text-right sm:block">
          <p className="text-xs font-medium text-foreground">Research Analyst</p>
          <p className="text-[11px] text-muted-foreground">Philippines Workspace</p>
        </div>
        <div
          className="flex h-9 w-9 items-center justify-center rounded-full border border-border bg-secondary text-foreground"
          title="User profile placeholder"
        >
          <User className="h-4 w-4" />
        </div>
      </div>
    </header>
  );
}
