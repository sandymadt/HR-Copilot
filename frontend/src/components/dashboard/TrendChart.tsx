import React from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { JoiningTrendPoint } from "../../types";

export const TrendChart: React.FC<{ trends: JoiningTrendPoint[] }> = ({ trends }) => (
  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
    <h3 className="mb-4 text-base font-semibold text-slate-900 dark:text-white">
      Joining Trend
    </h3>
    {trends.length === 0 ? (
      <p className="text-sm text-slate-500">No joining trend data available.</p>
    ) : (
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={trends}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="month" tick={{ fontSize: 12 }} />
            <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="hires"
              name="New Hires"
              stroke="#10b981"
              strokeWidth={2.5}
              dot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    )}
  </div>
);
