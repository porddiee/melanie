"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { HistoricalPoint } from "@/types/analysis";
import type { PredictedPoint } from "@/types/prediction";

interface ChartRow {
  year: number;
  historical?: number;
  predicted?: number;
}

export function PredictionChart({
  historical,
  predicted,
  unit,
}: {
  historical: HistoricalPoint[];
  predicted: PredictedPoint[];
  unit: string;
}) {
  const rows: ChartRow[] = historical.map((h, idx) => ({
    year: h.year,
    historical: h.value,
    // Connect predicted line from the final historical observation
    ...(idx === historical.length - 1 && predicted.length > 0
      ? { predicted: h.value }
      : {}),
  }));

  for (const p of predicted) {
    rows.push({
      year: p.year,
      predicted: p.predicted_value,
    });
  }

  return (
    <div className="h-80 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={rows} margin={{ top: 10, right: 16, left: 4, bottom: 4 }}>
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
            formatter={(val, name) => [
              `${Number(val).toLocaleString()} ${unit}`.trim(),
              name === "historical" ? "Historical" : "Predicted (Estimate)",
            ]}
            contentStyle={{
              backgroundColor: "#FFFFFF",
              borderColor: "#E2E4E0",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#252B27",
            }}
          />
          <Legend
            formatter={(val) =>
              val === "historical" ? "Historical Observed" : "Predicted (Estimate)"
            }
          />
          <Line
            type="monotone"
            dataKey="historical"
            stroke="#244C3A"
            strokeWidth={2.5}
            dot={{ r: 4, fill: "#244C3A" }}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="predicted"
            stroke="#8C6D3F"
            strokeWidth={2.5}
            strokeDasharray="6 4"
            dot={{ r: 4, fill: "#E8DCC3", stroke: "#8C6D3F", strokeWidth: 2 }}
            connectNulls={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
