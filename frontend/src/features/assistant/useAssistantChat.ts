"use client";

import { useCallback, useRef, useState } from "react";
import type { SendMessage } from "./sendMessage";

export type ChatMessage =
  | { key: string; author: "assistant"; text: string; quickReplies: string[] }
  | { key: string; author: "courier"; text: string; status: "sending" | "sent" | "failed" };

export const GREETING: ChatMessage = {
  key: "greeting",
  author: "assistant",
  text: "Oi! Me conta o que está acontecendo no seu corre que eu te ajudo a resolver.",
  quickReplies: ["Cliente não atende", "Não acho o endereço", "Loja atrasou o pedido"],
};

export interface AssistantChat {
  messages: ChatMessage[];
  /** True while a message waits for its reply; the typing indicator shows. */
  pending: boolean;
  send: (text: string) => void;
  retry: (key: string) => void;
}

export function useAssistantChat(sendMessage: SendMessage): AssistantChat {
  const [messages, setMessages] = useState<ChatMessage[]>([GREETING]);
  const [pending, setPending] = useState(false);
  // Refs, not state: the id and the in-flight guard must be current inside the same tick.
  const conversationId = useRef<string | null>(null);
  const inFlight = useRef(false);
  const nextKey = useRef(0);

  const deliver = useCallback(
    async (key: string, text: string) => {
      inFlight.current = true;
      setPending(true);
      try {
        const response = await sendMessage({ conversationId: conversationId.current, text });
        conversationId.current = response.conversationId;
        setMessages((list) => [
          ...list.map((m) => (m.key === key && m.author === "courier" ? { ...m, status: "sent" as const } : m)),
          {
            key: `reply-${nextKey.current++}`,
            author: "assistant",
            text: response.reply.text,
            quickReplies: response.reply.quickReplies,
          },
        ]);
      } catch {
        setMessages((list) =>
          list.map((m) => (m.key === key && m.author === "courier" ? { ...m, status: "failed" as const } : m)),
        );
      } finally {
        inFlight.current = false;
        setPending(false);
      }
    },
    [sendMessage],
  );

  const send = useCallback(
    (raw: string) => {
      const text = raw.trim();
      if (!text || inFlight.current) return;
      const key = `sent-${nextKey.current++}`;
      setMessages((list) => [...list, { key, author: "courier", text, status: "sending" }]);
      void deliver(key, text);
    },
    [deliver],
  );

  const retry = useCallback(
    (key: string) => {
      if (inFlight.current) return;
      const target = messages.find((m) => m.key === key);
      if (!target || target.author !== "courier" || target.status !== "failed") return;
      // Move the retried message to the end so the reply lands right under it.
      setMessages((list) => [
        ...list.filter((m) => m.key !== key),
        { ...target, status: "sending" },
      ]);
      void deliver(key, target.text);
    },
    [deliver, messages],
  );

  return { messages, pending, send, retry };
}
