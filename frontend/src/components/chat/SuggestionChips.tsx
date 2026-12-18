import React from "react";

const SUGGESTIONS = [
  "What is my current leave balance?",
  "What is our hybrid and remote work policy?",
  "Show headcount and workforce analytics",
  "Find employee Priya Nair",
  "Show onboarding checklist status",
];

export const SuggestionChips: React.FC<{ onSelect: (prompt: string) => void }> = ({
  onSelect,
}) => (
  <div className="flex flex-wrap gap-2">
    {SUGGESTIONS.map((prompt) => (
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
