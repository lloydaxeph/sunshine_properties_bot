import { useCallback, useEffect, useRef, useState } from "react";

import { getOrCreateSessionId } from "../../../shared/lib/session";
import { ApiError } from "../../../shared/types/api.types";
import * as chatService from "../services/chatService";
import type { Message } from "../types/chat.types";

function createMessageId(): string {
  return crypto.randomUUID();
}

export interface UseChatResult {
  messages: Message[];
  sendMessage: (text: string) => Promise<void>;
  isTyping: boolean;
  isLoadingHistory: boolean;
  error: string | null;
}

export function useChat(): UseChatResult {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isTyping, setIsTyping] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const sessionIdRef = useRef<string>(getOrCreateSessionId());

  useEffect(() => {
    let cancelled = false;

    async function loadHistory(): Promise<void> {
      try {
        const history = await chatService.getHistory(sessionIdRef.current);
        if (cancelled) return;
        setMessages(
          history.messages.map((m) => ({
            id: createMessageId(),
            role: m.role,
            content: m.content,
            createdAt: m.created_at,
          })),
        );
      } catch {
        // A fresh session with no prior history is expected and not an error;
        // any real connectivity issue will surface on the first sendMessage call.
      } finally {
        if (!cancelled) {
          setIsLoadingHistory(false);
        }
      }
    }

    void loadHistory();
    return () => {
      cancelled = true;
    };
  }, []);

  const sendMessage = useCallback(async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    setError(null);
    const userMessage: Message = {
      id: createMessageId(),
      role: "user",
      content: trimmed,
      createdAt: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsTyping(true);

    try {
      const response = await chatService.sendMessage(sessionIdRef.current, trimmed);
      const assistantMessage: Message = {
        id: createMessageId(),
        role: "assistant",
        content: response.reply,
        createdAt: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (err) {
      const detail = err instanceof ApiError ? err.detail : "Could not reach the server. Please try again.";
      setError(detail);
    } finally {
      setIsTyping(false);
    }
  }, []);

  return { messages, sendMessage, isTyping, isLoadingHistory, error };
}
