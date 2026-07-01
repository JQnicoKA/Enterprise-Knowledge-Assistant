"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  deleteDocument,
  listDocuments,
  reindexAll,
  reindexDocument,
} from "@/lib/api";
import type { DocumentResponse } from "@/lib/types";

const STATUS_TONE: Record<string, string> = {
  indexed: "bg-emerald-100 text-emerald-700",
  processing: "bg-amber-100 text-amber-700",
  pending: "bg-slate-100 text-slate-600",
  failed: "bg-rose-100 text-rose-700",
};

export function DocumentsTable() {
  const [docs, setDocs] = useState<DocumentResponse[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await listDocuments(100, 0);
      setDocs(result.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load documents.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function onDelete(id: string) {
    await deleteDocument(id);
    await refresh();
  }

  async function onReindex(id: string) {
    await reindexDocument(id);
    await refresh();
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white">
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
        <h2 className="font-semibold text-slate-900">Documents</h2>
        <div className="flex gap-2">
          <button
            onClick={() => reindexAll().then(refresh)}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50"
            type="button"
          >
            Rebuild index
          </button>
          <button
            onClick={refresh}
            className="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-medium text-white"
            type="button"
          >
            Refresh
          </button>
        </div>
      </div>

      {error && <p className="p-4 text-sm text-rose-600">{error}</p>}
      {loading && <p className="p-4 text-sm text-slate-400">Loading…</p>}

      {!loading && docs.length === 0 && (
        <p className="p-4 text-sm text-slate-400">No documents yet.</p>
      )}

      {docs.length > 0 && (
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase tracking-wide text-slate-400">
            <tr>
              <th className="px-4 py-2">Title / source</th>
              <th className="px-4 py-2">Type</th>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Chunks</th>
              <th className="px-4 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {docs.map((doc) => (
              <tr key={doc.id} className="border-t border-slate-100">
                <td className="px-4 py-2">
                  <div className="font-medium text-slate-800">
                    {doc.title ?? "(untitled)"}
                  </div>
                  <div className="text-xs text-slate-400">{doc.source}</div>
                </td>
                <td className="px-4 py-2 text-slate-600">{doc.source_type}</td>
                <td className="px-4 py-2">
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                      STATUS_TONE[doc.status] ?? "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {doc.status}
                  </span>
                </td>
                <td className="px-4 py-2 text-slate-600">{doc.chunk_count}</td>
                <td className="px-4 py-2 text-right">
                  <button
                    onClick={() => onReindex(doc.id)}
                    className="mr-2 text-xs text-brand-600 hover:underline"
                    type="button"
                  >
                    Reindex
                  </button>
                  <button
                    onClick={() => onDelete(doc.id)}
                    className="text-xs text-rose-600 hover:underline"
                    type="button"
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
