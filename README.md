# Enterprise Knowledge Assistant (EKA)

> A production-grade **Retrieval-Augmented Generation (RAG)** platform — ingest your
> knowledge sources, search them with hybrid retrieval + reranking, and get
> grounded, **cited** answers from an LLM.

[![CI](https://github.com/your-org/enterprise-knowledge-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/enterprise-knowledge-assistant/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-Apache--2.0-green)

---

## ✨ Vision

EKA is built like a real industrial platform, not a tutorial: Clean Architecture,
full typing, tests, observability, and a Kubernetes/Helm deployment path.

| Capability | Tech |
|------------|------|
| Ingestion | PDF · DOCX · Markdown · GitHub repos · websites |
| Retrieval | Vector (Qdrant) · BM25 · Hybrid · Metadata filtering · Cross-encoder reranking |
| Generation | OpenAI / Ollama with mandatory source citations |
| API | FastAPI (`/documents`, `/ask`, `/reindex`, `/health`, `/metrics`) |
| Frontend | Next.js · React · Tailwind · TypeScript |
| Data | PostgreSQL · Redis · Qdrant |
| MLOps | Docker · Docker Compose · Kubernetes · Helm · GitHub Actions |
| Observability | Prometheus · Grafana |
| Evaluation | Ragas · DeepEval |

> **Build status:** this repository is being built **step by step**. See the
> [roadmap](#-roadmap). The current step is **Step 1 — Foundations**.

## 🏛️ Architecture

Clean Architecture with inward-pointing dependencies
(`api → application → domain`, `infrastructure` implements domain ports).
Full diagrams in [`docs/architecture.md`](docs/architecture.md).

```
src/eka/
├── core/            # config · logging · exceptions
├── api/             # FastAPI app, routers, middleware, error handling
├── domain/          # entities, value objects, ports        (step 2)
├── application/     # use cases                              (step 2)
└── infrastructure/  # DB, vector store, cache, LLM adapters  (step 3+)
```

## 🚀 Quickstart (local)

> Requires Python **3.11+** (production targets 3.12). Docker is optional at this
> step — it is only needed to run the infrastructure services from step 3 onward.

```bash
# 1. Create a virtual environment and install
make venv
make install

# 2. Configure
cp .env.example .env

# 3. Run quality gates (lint + types + tests)
make check

# 4. Start the API
make run
# -> http://localhost:8000/docs
```

Check it is alive:

```bash
curl -s http://localhost:8000/health | python3 -m json.tool
```

### Infrastructure (optional at this step)

```bash
make up     # starts Postgres, Redis, Qdrant via docker compose
make down   # stops them
```

## 🧪 Development

```bash
make lint        # ruff lint
make format      # ruff format + autofix
make typecheck   # mypy (strict)
make test        # pytest + coverage
make check       # all of the above
make hooks       # install pre-commit hooks
```

| Tool | Purpose |
|------|---------|
| ruff | Linting & formatting |
| mypy | Strict static typing |
| pytest | Unit + integration tests with coverage |
| pre-commit | Local quality gate before each commit |

## 🗺️ Roadmap

- [x] **Step 1** — Foundations (architecture, config, logging, errors, health API, CI)
- [x] **Step 2** — Domain & ports (entities, value objects, ports, RAG use case)
- [x] **Step 3** — Persistence (PostgreSQL + SQLAlchemy + Alembic, Redis cache)
- [x] **Step 4** — Ingestion (PDF/DOCX/MD/GitHub/Web, cleaning, chunking)
- [x] **Step 5** — Embeddings (Hashing + Sentence-Transformers) + Qdrant indexing
- [x] **Step 6** — Retrieval (vector + BM25 + hybrid RRF + reranking)
- [x] **Step 7** — RAG pipeline + LLM providers (OpenAI/Anthropic/Ollama/offline) + citations + answer cache
- [x] **Step 8** — Full API (`/ask`, `/documents`, `/reindex`) + composition root + readiness + API-key auth + rate limiting
- [x] **Step 9** — Monitoring: Prometheus `/metrics` + metered adapters + Grafana dashboard
- [x] **Step 10** — Evaluation: faithfulness/precision/recall/relevancy + latency/cost + JSON/MD/HTML reports
- [x] **Step 11** — Frontend (Next.js/React/Tailwind/TS): chat, citations, upload, history, admin
- [ ] **Step 12** — Deployment (Docker, Kubernetes, Helm, CD)

## 📄 License

Apache-2.0.
