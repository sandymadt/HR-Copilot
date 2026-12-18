import { useCallback, useEffect, useState } from "react";
import { aiApi } from "../services/api";
import type { ChatMessageItem, ChatSession } from "../types";

export const useChat = () => {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | undefined>(undefined);
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = useCallback(async () => {
    try {
      const data = await aiApi.sessions();
      setSessions(data);
    } catch {
      // Non-fatal on initial load
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  const selectSession = async (sessionId: number) => {
    setActiveSessionId(sessionId);
    const history = await aiApi.messages(sessionId);
    setMessages(history);
  };

  const startNewSession = () => {
    setActiveSessionId(undefined);
    setMessages([]);
    setError(null);
  };

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    setSending(true);
    setError(null);
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);

    try {
      const resp = await aiApi.chat(trimmed, activeSessionId);
      setActiveSessionId(resp.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: resp.reply,
          tool_calls: resp.tool_results,
          citations: resp.citations,
        },
      ]);
      await loadSessions();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to reach HR-Copilot.";
      setError(msg);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Sorry, I could not process your request right now." },
      ]);
    } finally {
      setSending(false);
    }
  };

  return {
    sessions,
    activeSessionId,
    messages,
    sending,
    error,
    selectSession,
    startNewSession,
    sendMessage,
  };
};
