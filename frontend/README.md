# EKA Frontend

A Next.js (App Router) + React + Tailwind + TypeScript UI for the Enterprise
Knowledge Assistant API.

## Features

- **Chat** with grounded, **cited** answers (sources, confidence score, response
  time, model, cost).
- **Add knowledge**: file upload (PDF/DOCX/Markdown/text), inline text/markdown,
  or a URL (web/GitHub).
- **History** persisted in the browser (localStorage).
- **Admin**: list documents, delete, per-document reindex, rebuild lexical index.

## Configure

```bash
cp .env.local.example .env.local
# NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
# NEXT_PUBLIC_API_KEY=            # only if the backend enforces API keys
```

The backend must allow the frontend origin (CORS) — `EKA_CORS_ORIGINS`
defaults to `["*"]` locally.

## Develop

```bash
npm install
npm run dev        # http://localhost:3000
npm run lint       # ESLint (next/core-web-vitals)
npm run typecheck  # tsc --noEmit
npm run build      # production build (also type-checks)
```

## Structure

```
src/
├── app/            # App Router pages: / (chat), /admin
├── components/     # ChatPanel, MessageBubble, Sources, UploadPanel, DocumentsTable, …
├── hooks/useChat   # chat state + localStorage history
└── lib/            # typed API client (api.ts) + shared types (types.ts)
```

The API client mirrors the backend response models; the whole UI talks to the
API only through `src/lib/api.ts`.
