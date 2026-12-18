import React, { useState } from "react";
import { ChevronDown, ChevronRight, Wrench } from "lucide-react";
import type { ToolExecutionResult } from "../../types";

export const ToolResultCard: React.FC<{ toolCall: ToolExecutionResult }> = ({ toolCall }) => {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 text-xs dark:border-slate-800 dark:bg-slate-950">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between px-3 py-2 text-left font-medium text-slate-700 dark:text-slate-300"
      >
        <span className="flex items-center gap-1.5">
          <Wrench className="h-3.5 w-3.5 text-brand-600" />
          MCP Tool: <code className="font-mono">{toolCall.tool_name}</code>
        </span>
        <span className="flex items-center gap-1.5">
          <span
            className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
              toolCall.success
                ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                : "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300"
            }`}
          >
            {toolCall.success ? "OK" : "ERR"}
          </span>
          {expanded ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
        </span>
      </button>
      {expanded && (
        <pre className="max-h-48 overflow-auto border-t border-slate-200 p-3 font-mono text-[11px] text-slate-600 dark:border-slate-800 dark:text-slate-400">
          {JSON.stringify(toolCall.result, null, 2)}
        </pre>
      )}
    </div>
  );
};
