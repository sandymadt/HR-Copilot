import React from "react";
import type { AnalyticsOverview } from "../../types";

export const TrendChart: React.FC<{ trends: AnalyticsOverview["leave_trends"] }> = ({
  trends,
}) => {
  const maxDays = Math.max(1, ...trends.map((t) => t.approved_days));

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <h3 className="mb-4 text-base font-semibold text-slate-900 dark:text-white">
        Monthly Leave Trends
      </h3>
      <div className="space-y-3">
        {trends.map((point) => {
          const pct = Math.min(100, Math.round((point.approved_days / maxDays) * 100));
          return (
            <div key={point.month} className="space-y-1">
              <div className="flex justify-between text-xs font-medium">
                <span className="text-slate-700 dark:text-slate-200">{point.month}</span>
                <span className="text-slate-500 dark:text-slate-400">
                  {point.approved_days} approved days · {point.pending_requests} pending
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                <div
                  className="h-full rounded-full bg-emerald-500 transition-all"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
        {trends.length === 0 && (
          <p className="text-sm text-slate-500">No leave requests recorded yet.</p>
        )}
      </div>
    </div>
  );
};
