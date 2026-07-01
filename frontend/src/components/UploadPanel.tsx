"use client";

import { useState } from "react";
import { ApiError, ingestText, uploadFile } from "@/lib/api";
import type { SourceType } from "@/lib/types";

type Mode = "file" | "text" | "url";

const FILE_TYPES: SourceType[] = ["pdf", "docx", "markdown", "text"];
const URL_TYPES: SourceType[] = ["web", "github"];

export function UploadPanel({ onIngested }: { onIngested?: () => void }) {
  const [mode, setMode] = useState<Mode>("file");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // form state
  const [file, setFile] = useState<File | null>(null);
  const [fileType, setFileType] = useState<SourceType>("pdf");
  const [text, setText] = useState("");
  const [title, setTitle] = useState("");
  const [uri, setUri] = useState("");
  const [uriType, setUriType] = useState<SourceType>("web");

  async function run(action: () => Promise<{ indexed: number }>) {
    setBusy(true);
    setStatus(null);
    setError(null);
    try {
      const result = await action();
      setStatus(`Ingested and indexed ${result.indexed} document(s).`);
      onIngested?.();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Ingestion failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <h2 className="mb-3 font-semibold text-slate-900">Add knowledge</h2>

      <div className="mb-4 flex gap-1 rounded-lg bg-slate-100 p-1 text-sm">
        {(["file", "text", "url"] as Mode[]).map((m) => (
          <button
            key={m}
            type="button"
            onClick={() => setMode(m)}
            className={`flex-1 rounded-md px-2 py-1 capitalize ${
              mode === m ? "bg-white shadow-sm" : "text-slate-500"
            }`}
          >
            {m}
          </button>
        ))}
      </div>

      {mode === "file" && (
        <div className="space-y-3">
          <input
            type="file"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="block w-full text-sm"
          />
          <select
            value={fileType}
            onChange={(e) => setFileType(e.target.value as SourceType)}
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          >
            {FILE_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={busy || !file}
            onClick={() => file && run(() => uploadFile(file, fileType))}
            className="w-full rounded-lg bg-brand-600 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            Upload &amp; index
          </button>
        </div>
      )}

      {mode === "text" && (
        <div className="space-y-3">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Title (optional)"
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          />
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste text or markdown…"
            rows={5}
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          />
          <button
            type="button"
            disabled={busy || text.trim().length === 0}
            onClick={() =>
              run(() =>
                ingestText({
                  source_type: "markdown",
                  text,
                  title: title || undefined,
                }),
              )
            }
            className="w-full rounded-lg bg-brand-600 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            Ingest text
          </button>
        </div>
      )}

      {mode === "url" && (
        <div className="space-y-3">
          <select
            value={uriType}
            onChange={(e) => setUriType(e.target.value as SourceType)}
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          >
            {URL_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <input
            value={uri}
            onChange={(e) => setUri(e.target.value)}
            placeholder={uriType === "github" ? "owner/repo or URL" : "https://…"}
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          />
          <button
            type="button"
            disabled={busy || uri.trim().length === 0}
            onClick={() => run(() => ingestText({ source_type: uriType, uri }))}
            className="w-full rounded-lg bg-brand-600 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            Ingest URL
          </button>
        </div>
      )}

      {status && <p className="mt-3 text-sm text-emerald-600">{status}</p>}
      {error && <p className="mt-3 text-sm text-rose-600">{error}</p>}
    </div>
  );
}
