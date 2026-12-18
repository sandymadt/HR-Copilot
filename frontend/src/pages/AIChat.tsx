import React, { useState } from "react";
import { MessageSquarePlus, Send } from "lucide-react";
import { PageWrapper } from "../components/layout/PageWrapper";
import { ChatMessage } from "../components/chat/ChatMessage";
import { SuggestionChips } from "../components/chat/SuggestionChips";
import { Button } from "../components/ui/Button";
import { useChat } from "../hooks/useChat";

export const AIChat: React.FC = () => {
  const {
    sessions,
    activeSessionId,
    messages,
    sending,
    selectSession,
    startNewSession,
    sendMessage,
  } = useChat();
  const [input, setInput] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const text = input;
    setInput("");
    await sendMessage(text);
  };

  return (
    <PageWrapper title="AI HR-Copilot">
      <div className="grid h-[calc(100vh-9rem)] gap-4 lg:grid-cols-4">
        {/* Session History Sidebar */}
        <div className="hidden flex-col rounded-2xl border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900 lg:flex">
          <Button variant="secondary" size="sm" onClick={startNewSession} className="mb-3 w-full">
            <MessageSquarePlus className="h-4 w-4" />
            New Chat
          </Button>
          <div className="flex-1 space-y-1 overflow-y-auto">
            {sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => void selectSession(s.id)}
                className={`w-full truncate rounded-lg px-3 py-2 text-left text-xs font-medium transition ${
                  activeSessionId === s.id
                    ? "bg-brand-50 text-brand-700 dark:bg-brand-900/30 dark:text-brand-100"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                {s.title}
              </button>
            ))}
            {sessions.length === 0 && (
              <p className="px-2 py-4 text-xs text-slate-400">No past conversations yet.</p>
            )}
          </div>
        </div>

        {/* Main Chat Pane */}
        <div className="flex flex-col rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 lg:col-span-3">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
                <div>
                  <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                    Ask HR-Copilot anything
                  </h2>
                  <p className="mt-1 text-sm text-slate-500">
                    Powered by MCP tools and the company HR Policy RAG pipeline.
                  </p>
                </div>
                <SuggestionChips onSelect={(prompt) => void sendMessage(prompt)} />
              </div>
            ) : (
              messages.map((msg, idx) => <ChatMessage key={idx} message={msg} />)
            )}
          </div>

          <form
            onSubmit={handleSubmit}
            className="flex items-center gap-2 border-t border-slate-200 p-4 dark:border-slate-800"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about leave balances, remote work policy, headcount, or employees..."
              className="flex-1 rounded-xl border border-slate-300 bg-slate-50 px-4 py-2.5 text-sm focus:border-brand-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            />
            <Button type="submit" disabled={sending || !input.trim()}>
              <Send className="h-4 w-4" />
              {sending ? "Thinking..." : "Send"}
            </Button>
          </form>
        </div>
      </div>
    </PageWrapper>
  );
};
