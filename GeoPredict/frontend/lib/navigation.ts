export interface NavItem {
  label: string;
  href: string;
  description: string;
  iconName: "dashboard" | "analysis" | "prediction" | "datasets" | "settings";
}

export const NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    href: "/",
    description: "Philippine regional overview and spatial readiness",
    iconName: "dashboard",
  },
  {
    label: "Analysis",
    href: "/analysis",
    description: "Regional indicators and spatial comparisons",
    iconName: "analysis",
  },
  {
    label: "Prediction",
    href: "/prediction",
    description: "Regional development forecasts and scenarios",
    iconName: "prediction",
  },
  {
    label: "Datasets",
    href: "/datasets",
    description: "Geographic boundaries and socioeconomic datasets",
    iconName: "datasets",
  },
  {
    label: "Settings",
    href: "/settings",
    description: "Platform configuration and system connectivity",
    iconName: "settings",
  },
];

export function getNavItemByPath(pathname: string): NavItem {
  return (
    NAV_ITEMS.find((item) =>
      item.href === "/" ? pathname === "/" : pathname.startsWith(item.href)
    ) ?? NAV_ITEMS[0]
  );
}
