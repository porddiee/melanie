"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export interface PlaceholderSeriesPoint {
  label: string;
  value: number;
}

interface PlaceholderBarChartProps {
  data: PlaceholderSeriesPoint[];
  valueLabel?: string;
}

export function PlaceholderBarChart({
  data,
  valueLabel = "Placeholder Index",
}: PlaceholderBarChartProps) {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E4E0" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: "#777F78" }}
            axisLine={{ stroke: "#E2E4E0" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#777F78" }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#FFFFFF",
              borderColor: "#E2E4E0",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#252B27",
            }}
          />
          <Bar
            dataKey="value"
            name={valueLabel}
            fill="#244C3A"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
