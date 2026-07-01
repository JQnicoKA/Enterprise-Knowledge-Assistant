// Typed client for the EKA API.

import type {
  AskResponse,
  DocumentList,
  DocumentResponse,
  ErrorEnvelope,
  IngestResponse,
  SourceType,
} from "@/lib/types";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";
const API_KEY = process.env.NEXT_PUBLIC_API_KEY ?? "";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly code: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function headers(extra?: Record<string, string>): Record<string, string> {
  const base: Record<string, string> = { ...extra };
  if (API_KEY) base["X-API-Key"] = API_KEY;
  return base;
}

async function parseError(response: Response): Promise<never> {
  let code = "http_error";
  let message = `Request failed (${response.status})`;
  try {
    const body = (await response.json()) as ErrorEnvelope;
    code = body.code ?? code;
    message = body.message ?? message;
  } catch {
    // Non-JSON error body; keep defaults.
  }
  throw new ApiError(message, code, response.status);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, init);
  if (!response.ok) await parseError(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export function ask(payload: {
  question: string;
  top_k?: number;
  rerank_top_k?: number;
  filters?: Record<string, string>;
}): Promise<AskResponse> {
  return request<AskResponse>("/ask", {
    method: "POST",
    headers: headers({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
}

export function ingestText(payload: {
  source_type: SourceType;
  uri?: string;
  text?: string;
  title?: string;
  tags?: string[];
}): Promise<IngestResponse> {
  return request<IngestResponse>("/documents", {
    method: "POST",
    headers: headers({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
}

export function uploadFile(
  file: File,
  sourceType: SourceType,
): Promise<IngestResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("source_type", sourceType);
  return request<IngestResponse>("/documents/upload", {
    method: "POST",
    headers: headers(),
    body: form,
  });
}

export function listDocuments(limit = 50, offset = 0): Promise<DocumentList> {
  return request<DocumentList>(`/documents?limit=${limit}&offset=${offset}`, {
    headers: headers(),
  });
}

export function deleteDocument(id: string): Promise<void> {
  return request<void>(`/documents/${id}`, {
    method: "DELETE",
    headers: headers(),
  });
}

export function reindexDocument(id: string): Promise<DocumentResponse> {
  return request<DocumentResponse>(`/documents/${id}/reindex`, {
    method: "POST",
    headers: headers(),
  });
}

export function reindexAll(): Promise<{ status: string }> {
  return request<{ status: string }>("/reindex", {
    method: "POST",
    headers: headers(),
  });
}
