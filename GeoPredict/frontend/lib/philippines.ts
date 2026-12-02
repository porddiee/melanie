export type AdminLevel = "region" | "province" | "city_municipality";

export interface PhilippineRegion {
  code: string;
  name: string;
  shortName: string;
  islandGroup: "Luzon" | "Visayas" | "Mindanao";
  center: [number, number];
}

export const PHILIPPINES_CENTER: [number, number] = [12.8797, 121.774];
export const PHILIPPINES_DEFAULT_ZOOM = 6;

/**
 * 18 Administrative Regions of the Philippines (including NIR).
 */
export const PHILIPPINE_REGIONS: PhilippineRegion[] = [
  { code: "NCR", name: "National Capital Region", shortName: "NCR", islandGroup: "Luzon", center: [14.5995, 120.9842] },
  { code: "CAR", name: "Cordillera Administrative Region", shortName: "CAR", islandGroup: "Luzon", center: [17.3513, 121.1719] },
  { code: "R01", name: "Region I (Ilocos Region)", shortName: "Region I", islandGroup: "Luzon", center: [16.0832, 120.62] },
  { code: "R02", name: "Region II (Cagayan Valley)", shortName: "Region II", islandGroup: "Luzon", center: [17.6132, 121.727] },
  { code: "R03", name: "Region III (Central Luzon)", shortName: "Region III", islandGroup: "Luzon", center: [15.4828, 120.712] },
  { code: "R4A", name: "Region IV-A (CALABARZON)", shortName: "Region IV-A", islandGroup: "Luzon", center: [14.1008, 121.0794] },
  { code: "R4B", name: "MIMAROPA Region", shortName: "MIMAROPA", islandGroup: "Luzon", center: [12.8797, 121.4] },
  { code: "R05", name: "Region V (Bicol Region)", shortName: "Region V", islandGroup: "Luzon", center: [13.421, 123.4137] },
  { code: "R06", name: "Region VI (Western Visayas)", shortName: "Region VI", islandGroup: "Visayas", center: [11.005, 122.5373] },
  { code: "R07", name: "Region VII (Central Visayas)", shortName: "Region VII", islandGroup: "Visayas", center: [10.3157, 123.8854] },
  { code: "R08", name: "Region VIII (Eastern Visayas)", shortName: "Region VIII", islandGroup: "Visayas", center: [11.2445, 125.0038] },
  { code: "NIR", name: "Negros Island Region", shortName: "NIR", islandGroup: "Visayas", center: [10.0, 123.0] },
  { code: "R09", name: "Region IX (Zamboanga Peninsula)", shortName: "Region IX", islandGroup: "Mindanao", center: [7.8327, 123.4357] },
  { code: "R10", name: "Region X (Northern Mindanao)", shortName: "Region X", islandGroup: "Mindanao", center: [8.4542, 124.6319] },
  { code: "R11", name: "Region XI (Davao Region)", shortName: "Region XI", islandGroup: "Mindanao", center: [7.1907, 125.4553] },
  { code: "R12", name: "Region XII (SOCCSKSARGEN)", shortName: "Region XII", islandGroup: "Mindanao", center: [6.2707, 124.6857] },
  { code: "R13", name: "Region XIII (Caraga)", shortName: "Region XIII", islandGroup: "Mindanao", center: [8.9475, 125.5406] },
  { code: "BARMM", name: "Bangsamoro Autonomous Region in Muslim Mindanao", shortName: "BARMM", islandGroup: "Mindanao", center: [7.2047, 124.231] },
];

export const ADMIN_LEVEL_LABELS: Record<AdminLevel, string> = {
  region: "Administrative Regions (18)",
  province: "Provinces",
  city_municipality: "Cities & Municipalities",
};
