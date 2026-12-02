"use client";

import { useEffect, useMemo, useRef } from "react";
import type { Feature } from "geojson";
import L from "leaflet";
import {
  PHILIPPINES_CENTER,
  PHILIPPINES_DEFAULT_ZOOM,
} from "@/lib/philippines";
import type { GeoBoundaryCollection } from "@/services/geoService";
import type { ChoroplethResponse } from "@/types/dashboard";
import type { GeoBoundaryProperties } from "@/types/geo";

const CHOROPLETH_SCALE = ["#E8DCC3", "#B5BFA1", "#7C967A", "#466E56", "#244C3A"];

interface PhilippinesMapProps {
  boundaries: GeoBoundaryCollection | null;
  selectedRegionCode?: string;
  selectedProvinceCode?: string;
  boundaryLevel: "region" | "province";
  choropleth?: ChoroplethResponse | null;
  onSelectRegion?: (code: string) => void;
  onSelectProvince?: (code: string) => void;
}

export default function PhilippinesMap({
  boundaries,
  selectedRegionCode = "",
  selectedProvinceCode = "",
  boundaryLevel,
  choropleth = null,
  onSelectRegion,
  onSelectProvince,
}: PhilippinesMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const geoLayerRef = useRef<L.GeoJSON | null>(null);

  const onSelectRegionRef = useRef(onSelectRegion);
  const onSelectProvinceRef = useRef(onSelectProvince);
  useEffect(() => {
    onSelectRegionRef.current = onSelectRegion;
    onSelectProvinceRef.current = onSelectProvince;
  }, [onSelectRegion, onSelectProvince]);

  const choroplethMap = useMemo(() => {
    if (!choropleth || choropleth.items.length === 0) return null;
    const values = choropleth.items.map((i) => i.value);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const lookup = new Map(choropleth.items.map((i) => [i.psgc_code, i]));
    return { lookup, min, max, label: choropleth.label };
  }, [choropleth]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    if ((container as HTMLDivElement & { _leaflet_id?: number })._leaflet_id) {
      delete (container as HTMLDivElement & { _leaflet_id?: number })._leaflet_id;
    }

    const map = L.map(container, {
      center: PHILIPPINES_CENTER,
      zoom: PHILIPPINES_DEFAULT_ZOOM,
      minZoom: 5,
      maxZoom: 15,
      scrollWheelZoom: true,
    });

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    mapRef.current = map;

    return () => {
      geoLayerRef.current = null;
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (geoLayerRef.current) {
      geoLayerRef.current.remove();
      geoLayerRef.current = null;
    }

    if (!boundaries || boundaries.features.length === 0) {
      map.setView(PHILIPPINES_CENTER, PHILIPPINES_DEFAULT_ZOOM, {
        animate: true,
      });
      return;
    }

    const getChoroplethColor = (psgcCode: string): string => {
      if (!choroplethMap) return "#E8DCC3";
      const item = choroplethMap.lookup.get(psgcCode);
      if (!item) return "#E8DCC3";
      const span = choroplethMap.max - choroplethMap.min;
      const ratio = span > 0 ? (item.value - choroplethMap.min) / span : 0.5;
      const idx = Math.min(
        CHOROPLETH_SCALE.length - 1,
        Math.floor(ratio * CHOROPLETH_SCALE.length)
      );
      return CHOROPLETH_SCALE[idx];
    };

    const getStyle = (
      feature?: Feature<GeoJSON.Geometry, GeoBoundaryProperties>
    ): L.PathOptions => {
      const code = feature?.properties?.psgc_code ?? "";
      const isSelected =
        (boundaryLevel === "province" && code === selectedProvinceCode) ||
        (boundaryLevel === "region" && code === selectedRegionCode);

      if (isSelected) {
        return {
          color: "#244C3A",
          weight: 2.5,
          fillColor: "#244C3A",
          fillOpacity: 0.85,
        };
      }

      if (choroplethMap && boundaryLevel === "region") {
        return {
          color: "#252B27",
          weight: 1,
          fillColor: getChoroplethColor(code),
          fillOpacity: 0.72,
        };
      }

      return {
        color: "#244C3A",
        weight: 1.25,
        fillColor: "#E8DCC3",
        fillOpacity: 0.45,
      };
    };

    const layerGroup = L.geoJSON(boundaries, {
      style: (feature) =>
        getStyle(feature as Feature<GeoJSON.Geometry, GeoBoundaryProperties>),
      onEachFeature: (feature, layer) => {
        const props = feature.properties as GeoBoundaryProperties;
        const metricItem = choroplethMap?.lookup.get(props.psgc_code);
        const areaText =
          typeof props.area_km2 === "number"
            ? `${props.area_km2.toLocaleString()} km²`
            : "—";

        const metricLine = metricItem
          ? `<div style="margin-top:4px;padding-top:4px;border-top:1px solid #E2E4E0;color:#244C3A;font-weight:600">
               ${choroplethMap?.label}: ${metricItem.formatted_value}
               ${
                 metricItem.growth_pct !== null && metricItem.growth_pct !== undefined
                   ? `<span style="color:#777F78;font-weight:500"> (${metricItem.growth_pct > 0 ? "+" : ""}${metricItem.growth_pct}%)</span>`
                   : ""
               }
             </div>`
          : "";

        layer.bindTooltip(
          `<div style="font-size:12px;line-height:1.4;min-width:170px">
            <strong style="color:#252B27">${props.name}</strong><br/>
            <span style="color:#777F78;font-family:monospace;font-size:11px">PSGC ${props.psgc_code} • ${areaText}</span>
            ${metricLine}
          </div>`,
          { sticky: true }
        );

        layer.on({
          mouseover: (e) => {
            const target = e.target as L.Path;
            target.setStyle({ weight: 2.5, fillOpacity: 0.88 });
          },
          mouseout: () => {
            layerGroup.resetStyle(layer);
          },
          click: () => {
            if (boundaryLevel === "region") {
              onSelectRegionRef.current?.(props.psgc_code);
            } else {
              onSelectProvinceRef.current?.(props.psgc_code);
            }
          },
        });
      },
    }).addTo(map);

    geoLayerRef.current = layerGroup;

    if (selectedProvinceCode) {
      let matched = false;
      layerGroup.eachLayer((layer) => {
        const feature = (
          layer as L.Layer & {
            feature?: Feature<GeoJSON.Geometry, GeoBoundaryProperties>;
          }
        ).feature;
        if (feature?.properties?.psgc_code === selectedProvinceCode) {
          const bounds = (layer as L.Polygon).getBounds?.();
          if (bounds?.isValid()) {
            map.fitBounds(bounds, { padding: [24, 24], maxZoom: 10 });
            matched = true;
          }
        }
      });
      if (matched) return;
    }

    const bounds = layerGroup.getBounds();
    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [16, 16] });
    }
  }, [
    boundaries,
    boundaryLevel,
    selectedRegionCode,
    selectedProvinceCode,
    choroplethMap,
  ]);

  return (
    <div
      ref={containerRef}
      className="h-full w-full rounded-lg"
      aria-label="Interactive Philippines Map"
    />
  );
}
