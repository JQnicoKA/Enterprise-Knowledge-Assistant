import type { AskResponse } from "@/lib/types";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { Sources } from "@/components/Sources";

export interface ChatTurn {
  id: string;
  question: string;
  response?: AskResponse;
  error?: string;
  pending?: boolean;
}

export function MessageBubble({ turn }: { turn: ChatTurn }) {
  return (
    <div className="space-y-2">
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-2xl rounded-br-sm bg-brand-600 px-4 py-2 text-white">
          {turn.question}
        </div>
      </div>

      <div className="flex justify-start">
        <div className="max-w-[85%] rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-3">
          {turn.pending && <p className="animate-pulse text-slate-400">Thinking…</p>}

          {turn.error && (
            <p className="text-rose-600">
              <span className="font-medium">Error:</span> {turn.error}
            </p>
          )}

          {turn.response && (
            <>
              <p className="whitespace-pre-wrap text-slate-800">
                {turn.response.answer}
              </p>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-400">
                <ConfidenceBadge value={turn.response.confidence} />
                <span>{turn.response.latency_ms.toFixed(0)} ms</span>
                <span>· {turn.response.model}</span>
                {turn.response.usage?.cost_usd != null && (
                  <span>· ${turn.response.usage.cost_usd.toFixed(5)}</span>
                )}
              </div>
              <Sources citations={turn.response.citations} />
            </>
          )}
        </div>
      </div>
    </div>
  );
}
