import type { Citation } from "@/lib/types";

export function Sources({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null;
  return (
    <div className="mt-3 space-y-2">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
        Sources
      </p>
      <ol className="space-y-2">
        {citations.map((c) => (
          <li
            key={`${c.marker}-${c.chunk_id}`}
            className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium text-slate-700">
                <span className="mr-1 text-brand-600">[{c.marker}]</span>
                {c.source}
              </span>
              <span className="text-xs text-slate-400">
                score {c.score.toFixed(3)}
                {c.page != null ? ` · p.${c.page}` : ""}
              </span>
            </div>
            <p className="mt-1 text-slate-500">{c.snippet}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
