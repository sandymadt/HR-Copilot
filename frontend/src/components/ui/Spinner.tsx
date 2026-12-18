import React from "react";

export const Spinner: React.FC<{ label?: string }> = ({ label = "Loading..." }) => (
  <div className="flex items-center justify-center gap-2 py-8 text-slate-500 dark:text-slate-400">
    <div className="h-5 w-5 animate-spin rounded-full border-2 border-brand-600 border-t-transparent" />
    <span className="text-sm">{label}</span>
  </div>
);
