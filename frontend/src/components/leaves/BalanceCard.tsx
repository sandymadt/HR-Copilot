import React from "react";
import type { LeaveBalance } from "../../types";

export const BalanceCard: React.FC<{ balance: LeaveBalance }> = ({ balance }) => {
  const usedPct = balance.total_days
    ? Math.min(100, Math.round((balance.used_days / balance.total_days) * 100))
    : 0;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold capitalize text-slate-900 dark:text-white">
          {balance.leave_type} Leave
        </span>
        <span className="text-xs text-slate-500">{balance.year}</span>
      </div>
      <div className="mt-2 text-2xl font-bold text-brand-600">
        {balance.remaining_days} <span className="text-xs font-normal text-slate-500">days left</span>
      </div>
      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
        <div className="h-full rounded-full bg-brand-600" style={{ width: `${usedPct}%` }} />
      </div>
      <div className="mt-1.5 text-xs text-slate-500">
        {balance.used_days} used of {balance.total_days} total days
      </div>
    </div>
  );
};
