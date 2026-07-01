"use client";

import { useEffect, useRef, useState } from "react";
import { useChat } from "@/hooks/useChat";
import { MessageBubble } from "@/components/MessageBubble";

export function ChatPanel() {
  const { turns, busy, send, clear } = useChat();
  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(5);
  const [rerankTopK, setRerankTopK] = useState(3);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns]);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || busy) return;
    setQuestion("");
    await send(trimmed, topK, rerankTopK);
  }

  return (
    <div className="flex h-[calc(100vh-9rem)] flex-col rounded-xl border border-slate-200 bg-white">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
        <h2 className="font-semibold text-slate-900">Chat</h2>
        <button
          onClick={clear}
          className="text-xs text-slate-400 hover:text-slate-600"
          type="button"
        >
          Clear history
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {turns.length === 0 && (
          <p className="mt-10 text-center text-slate-400">
            Ask a question about your ingested documents.
          </p>
        )}
        {turns.map((turn) => (
          <MessageBubble key={turn.id} turn={turn} />
        ))}
        <div ref={endRef} />
      </div>

      <form onSubmit={onSubmit} className="border-t border-slate-200 p-3">
        <div className="mb-2 flex items-center gap-3 text-xs text-slate-500">
          <label className="flex items-center gap-1">
            top_k
            <input
              type="number"
              min={1}
              max={50}
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
              className="w-16 rounded border border-slate-200 px-2 py-1"
            />
          </label>
          <label className="flex items-center gap-1">
            rerank_top_k
            <input
              type="number"
              min={1}
              max={50}
              value={rerankTopK}
              onChange={(e) => setRerankTopK(Number(e.target.value))}
              className="w-16 rounded border border-slate-200 px-2 py-1"
            />
          </label>
        </div>
        <div className="flex gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask anything…"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-brand-500"
          />
          <button
            type="submit"
            disabled={busy || question.trim().length === 0}
            className="rounded-lg bg-brand-600 px-4 py-2 font-medium text-white transition hover:bg-brand-700 disabled:opacity-50"
          >
            {busy ? "…" : "Send"}
          </button>
        </div>
      </form>
    </div>
  );
}
