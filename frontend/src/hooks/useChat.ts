import { useCallback, useEffect, useState } from "react";
import { aiApi } from "../services/api";
import type { ChatMessageItem, ChatSessionItem, PendingAction } from "../types";

export const useChat = () => {
  const [sessions, setSessions] = useState<ChatSessionItem[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | undefined>(undefined);
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [pendingActions, setPendingActions] = useState<PendingAction[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [sending, setSending] = useState(false);

  const loadSessions = useCallback(async () => {
    try {
      const data = await aiApi.sessions();
      setSessions(data);
    } catch {
      // Non-fatal
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  const selectSession = (session: ChatSessionItem) => {
    setActiveSessionId(session.id);
    const visible = session.messages.filter(
      (m) => m.role === "user" || m.role === "assistant"
    );
    setMessages(visible);
    setPendingActions([]);
  };

  const startNewSession = () => {
    setActiveSessionId(undefined);
    setMessages([]);
    setPendingActions([]);
  };

  const sendMessage = async (text: string, confirmed = false) => {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    setSending(true);
    const historySnapshot: Record<string, unknown>[] = messages.map((m) => ({
      role: m.role,
      content: m.content,
      ...(m.tool_calls ? { tool_calls: m.tool_calls } : {}),
      ...(m.pending_confirmation ? { pending_confirmation: true } : {}),
    }));

    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);

    try {
      const resp = await aiApi.chat({
        message: trimmed,
        history: historySnapshot,
        session_id: activeSessionId,
        confirmed,
      });
      setActiveSessionId(resp.session_id);
      setSuggestions(resp.suggested_questions || []);
      setPendingActions(resp.needs_confirmation ? resp.pending_actions : []);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: resp.response,
          tool_calls: resp.needs_confirmation ? resp.pending_actions : undefined,
          tool_results: resp.tool_results,
          pending_confirmation: resp.needs_confirmation,
        },
      ]);
      await loadSessions();
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Sorry, I could not process your request right now." },
      ]);
    } finally {
      setSending(false);
    }
  };

  const confirmPending = async () => {
    await sendMessage("Confirm", true);
  };

  const cancelPending = () => {
    setPendingActions([]);
  };

  return {
    sessions,
    activeSessionId,
    messages,
    pendingActions,
    suggestions,
    sending,
    selectSession,
    startNewSession,
    sendMessage,
    confirmPending,
    cancelPending,
  };
};
