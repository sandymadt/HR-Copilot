import React from "react";

const DEFAULT_PROMPTS = [
  "How many employees work in Engineering?",
  "Show pending leave approvals",
  "What is the leave balance of EMP004?",
  "Generate a monthly HR summary for 2026-12",
  "Create an onboarding checklist for EMP024",
];

export const SuggestionChips: React.FC<{
  prompts?: string[];
  onSelect: (prompt: string) => void;
}> = ({ prompts = DEFAULT_PROMPTS, onSelect }) => (
  <div className="flex flex-wrap gap-2">
    {prompts.map((prompt) => (
      <button
        key={prompt}
        type="button"
        onClick={() => onSelect(prompt)}
        className="rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium text-slate-700 transition hover:border-brand-500 hover:text-brand-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
      >
        {prompt}
      </button>
    ))}
  </div>
);
