import React from "react";

interface KPIWidgetProps {
  label: string;
  value: string | number;
  sublabel?: string;
  icon?: React.ReactNode;
}

export const KPIWidget: React.FC<KPIWidgetProps> = ({ label, value, sublabel, icon }) => (
  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
    <div className="flex items-center justify-between">
      <span className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</span>
      {icon && <div className="rounded-lg bg-brand-50 p-2 text-brand-600 dark:bg-brand-900/30">{icon}</div>}
    </div>
    <div className="mt-2 text-3xl font-bold text-slate-900 dark:text-white">{value}</div>
    {sublabel && <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">{sublabel}</div>}
  </div>
);
