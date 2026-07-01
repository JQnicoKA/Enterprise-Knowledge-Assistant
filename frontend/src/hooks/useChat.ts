"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError, ask } from "@/lib/api";
import type { ChatTurn } from "@/components/MessageBubble";

const STORAGE_KEY = "eka.chat.history";

function loadHistory(): ChatTurn[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as ChatTurn[]) : [];
  } catch {
    return [];
  }
}

export function useChat() {
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setTurns(loadHistory());
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    // Persist without the transient "pending" flag.
    const persisted = turns.filter((t) => !t.pending);
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(persisted));
  }, [turns]);

  const send = useCallback(
    async (question: string, topK: number, rerankTopK: number) => {
      const id = crypto.randomUUID();
      setBusy(true);
      setTurns((prev) => [...prev, { id, question, pending: true }]);
      try {
        const response = await ask({
          question,
          top_k: topK,
          rerank_top_k: rerankTopK,
        });
        setTurns((prev) =>
          prev.map((t) => (t.id === id ? { id, question, response } : t)),
        );
      } catch (err) {
        const message =
          err instanceof ApiError ? err.message : "Request failed.";
        setTurns((prev) =>
          prev.map((t) => (t.id === id ? { id, question, error: message } : t)),
        );
      } finally {
        setBusy(false);
      }
    },
    [],
  );

  const clear = useCallback(() => setTurns([]), []);

  return { turns, busy, send, clear };
}
