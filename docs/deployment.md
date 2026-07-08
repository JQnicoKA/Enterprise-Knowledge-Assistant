# Deployment architecture

## Topology

```mermaid
flowchart TB
    user([User]) --> ing[Ingress / LB]
    ing -->|/| fe[Frontend<br/>Next.js]
    ing -->|/api, /health, /metrics| api[API<br/>FastAPI · uvicorn]
    fe -->|REST| api

    api --> pg[(PostgreSQL)]
    api --> rd[(Redis)]
    api --> qd[(Qdrant)]
    api -->|optional| llm[LLM provider<br/>OpenAI / Anthropic / Ollama]

    subgraph Observability
      prom[Prometheus] -->|scrape /metrics| api
      graf[Grafana] --> prom
    end
```

## Build & release flow

```mermaid
flowchart LR
    push[push / tag] --> ci[CI: lint · types · tests · build]
    ci --> imgs[Build images]
    imgs --> ghcr[(GHCR)]
    ghcr --> helm[helm upgrade --install]
    helm --> k8s[(Kubernetes)]
```

## Runtime notes

- **Migrations**: the API image runs `alembic upgrade head` on startup
  (`EKA_RUN_MIGRATIONS=true`, default). In Kubernetes/Helm a dedicated
  pre-install/pre-upgrade **Job** runs them instead and the pods start with
  migrations disabled — avoids concurrent migrations across replicas.
- **Probes**: `livenessProbe` → `/health`, `readinessProbe` → `/health/ready`
  (returns 503 until PostgreSQL, Redis and Qdrant are reachable).
- **Scaling**: the API is stateless; an HPA scales it on CPU. The BM25 lexical
  index is per-pod and rebuilt from the repository (`POST /reindex`) — for large
  corpora, back retrieval with a shared search engine (see the retrieval README).
- **Config vs secrets**: non-secret settings come from a ConfigMap (`EKA_*`
  env), secrets (DB password, API keys) from a Secret. Both are injected via
  `envFrom`, matching the Pydantic Settings env schema.
- **Images**: non-root, multi-stage, minimal base (`python:3.12-slim`,
  `node:20-alpine`).

## Environments

| Concern | Local (`make run`) | Compose (`make stack`) | Kubernetes / Helm |
|---------|--------------------|------------------------|-------------------|
| Infra | none (readiness 503) | containers | managed / in-cluster |
| LLM | `extractive` (offline) | `extractive` | provider via secret |
| TLS / routing | — | host ports | Ingress + cert-manager |
| Scaling | 1 process | 1 replica | HPA 2–10 |
```
