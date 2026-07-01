// Types mirroring the EKA API (eka/api/models.py).

export interface Citation {
  marker: number;
  document_id: string;
  chunk_id: string;
  source: string;
  snippet: string;
  score: number;
  page: number | null;
}

export interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  cost_usd: number | null;
}

export interface AskResponse {
  question: string;
  answer: string;
  citations: Citation[];
  confidence: number;
  model: string;
  latency_ms: number;
  usage: TokenUsage | null;
}

export type SourceType = "pdf" | "docx" | "markdown" | "github" | "web" | "text";

export interface DocumentResponse {
  id: string;
  source_type: string;
  status: string;
  title: string | null;
  source: string;
  chunk_count: number;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface IngestResponse {
  documents: DocumentResponse[];
  indexed: number;
}

export interface DocumentList {
  items: DocumentResponse[];
  limit: number;
  offset: number;
  count: number;
}

export interface ErrorEnvelope {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  request_id?: string | null;
}
