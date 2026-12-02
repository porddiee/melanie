"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type {
  HistoricalPoint,
  RegionalComparisonItem,
} from "@/types/analysis";

export function HistoricalLineChart({
  data,
  indicatorName,
  unit,
}: {
  data: HistoricalPoint[];
  indicatorName: string;
  unit: string;
}) {
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 16, left: 4, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E4E0" vertical={false} />
          <XAxis
            dataKey="year"
            tick={{ fontSize: 11, fill: "#777F78" }}
            axisLine={{ stroke: "#E2E4E0" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#777F78" }}
            axisLine={false}
            tickLine={false}
            width={65}
            tickFormatter={(v: number) =>
              v >= 1_000_000
                ? `${(v / 1_000_000).toFixed(1)}M`
                : v >= 1_000
                  ? `${(v / 1_000).toFixed(0)}k`
                  : String(v)
            }
          />
          <Tooltip
            formatter={(val) => [
              `${Number(val).toLocaleString()} ${unit}`.trim(),
              indicatorName,
            ]}
            contentStyle={{
              backgroundColor: "#FFFFFF",
              borderColor: "#E2E4E0",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#252B27",
            }}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke="#244C3A"
            strokeWidth={2.5}
            dot={{ r: 4, fill: "#244C3A" }}
            activeDot={{ r: 6, fill: "#244C3A" }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RegionalComparisonBarChart({
  data,
  indicatorName,
  unit,
}: {
  data: RegionalComparisonItem[];
  indicatorName: string;
  unit: string;
}) {
  const chartData = data.slice(0, 18).map((item) => ({
    ...item,
    shortLabel:
      item.location_name.length > 18
        ? `${item.location_name.slice(0, 16)}…`
        : item.location_name,
  }));

  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={chartData}
          margin={{ top: 10, right: 16, left: 4, bottom: 48 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E4E0" vertical={false} />
          <XAxis
            dataKey="shortLabel"
            angle={-35}
            textAnchor="end"
            interval={0}
            height={70}
            tick={{ fontSize: 10, fill: "#777F78" }}
            axisLine={{ stroke: "#E2E4E0" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#777F78" }}
            axisLine={false}
            tickLine={false}
            width={65}
            tickFormatter={(v: number) =>
              v >= 1_000_000
                ? `${(v / 1_000_000).toFixed(1)}M`
                : v >= 1_000
                  ? `${(v / 1_000).toFixed(0)}k`
                  : String(v)
            }
          />
          <Tooltip
            formatter={(val) => [
              `${Number(val).toLocaleString()} ${unit}`.trim(),
              indicatorName,
            ]}
            labelFormatter={(_, payload) =>
              payload?.[0]?.payload?.location_name ?? ""
            }
            contentStyle={{
              backgroundColor: "#FFFFFF",
              borderColor: "#E2E4E0",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#252B27",
            }}
          />
          <Bar dataKey="value" radius={[4, 4, 0, 0]}>
            {chartData.map((entry) => (
              <Cell
                key={entry.psgc_code}
                fill={entry.is_selected ? "#244C3A" : "#C9B99A"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
