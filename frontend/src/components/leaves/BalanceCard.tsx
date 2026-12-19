import React from "react";
import type { LeaveBalance } from "../../types";

export const BalanceCard: React.FC<{ balance: LeaveBalance }> = ({ balance }) => {
  const buckets = [
    { label: "Casual", total: balance.casual_total, used: balance.casual_used, rem: balance.casual_remaining },
    { label: "Sick", total: balance.sick_total, used: balance.sick_used, rem: balance.sick_remaining },
    { label: "Earned", total: balance.earned_total, used: balance.earned_used, rem: balance.earned_remaining },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      {buckets.map((b) => {
        const pct = b.total ? Math.min(100, Math.round((b.used / b.total) * 100)) : 0;
        return (
          <div
            key={b.label}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-slate-900 dark:text-white">
                {b.label} Leave
              </span>
              <span className="text-xs text-slate-500">{balance.year}</span>
            </div>
            <div className="mt-2 text-2xl font-bold text-brand-600">
              {b.rem} <span className="text-xs font-normal text-slate-500">days left</span>
            </div>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <div className="h-full rounded-full bg-brand-600" style={{ width: `${pct}%` }} />
            </div>
            <div className="mt-1.5 text-xs text-slate-500">
              {b.used} used of {b.total} days
            </div>
          </div>
        );
      })}
    </div>
  );
};
