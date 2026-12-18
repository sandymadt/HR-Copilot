import React from "react";
import type { AnalyticsOverview } from "../../types";

export const DeptChart: React.FC<{ departments: AnalyticsOverview["departments"] }> = ({
  departments,
}) => {
  const maxHeadcount = Math.max(1, ...departments.map((d) => d.headcount));

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <h3 className="mb-4 text-base font-semibold text-slate-900 dark:text-white">
        Headcount by Department
      </h3>
      <div className="space-y-3">
        {departments.map((dept) => {
          const pct = Math.round((dept.headcount / maxHeadcount) * 100);
          return (
            <div key={dept.department_id} className="space-y-1">
              <div className="flex justify-between text-xs font-medium">
                <span className="text-slate-700 dark:text-slate-200">
                  {dept.department_name} ({dept.department_code})
                </span>
                <span className="text-slate-500 dark:text-slate-400">
                  {dept.headcount} staff · Avg ${dept.avg_salary.toLocaleString()}
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                <div
                  className="h-full rounded-full bg-brand-600 transition-all"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
        {departments.length === 0 && (
          <p className="text-sm text-slate-500">No department metrics available yet.</p>
        )}
      </div>
    </div>
  );
};
