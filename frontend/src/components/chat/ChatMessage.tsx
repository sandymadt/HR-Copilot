import React from "react";
import { Bot, User as UserIcon } from "lucide-react";
import type { ChatMessageItem } from "../../types";
import { ToolResultCard } from "./ToolResultCard";

export const ChatMessage: React.FC<{ message: ChatMessageItem }> = ({ message }) => {
  const isUser = message.role === "user";

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}>
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
          isUser
            ? "bg-brand-600 text-white"
            : "bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-200"
        }`}
      >
        {isUser ? <UserIcon className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div className={`max-w-2xl space-y-2 ${isUser ? "items-end text-right" : ""}`}>
        <div
          className={`whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
            isUser
              ? "bg-brand-600 text-white"
              : "border border-slate-200 bg-white text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-100"
          }`}
        >
          {message.content}
        </div>

        {message.tool_results && message.tool_results.length > 0 && (
          <div className="space-y-1.5 text-left">
            {message.tool_results.map((tr, idx) => (
              <ToolResultCard key={`${tr.tool_name}-${idx}`} toolResult={tr} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
