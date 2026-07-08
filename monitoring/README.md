# Monitoring

Prometheus + Grafana for the Enterprise Knowledge Assistant.

## What is exposed

The API exposes `GET /metrics` (Prometheus text format). Key series:

| Metric | Type | Meaning |
|--------|------|---------|
| `eka_http_requests_total{method,path,status}` | counter | HTTP requests |
| `eka_http_request_duration_seconds` | histogram | HTTP latency |
| `eka_rag_questions_total` | counter | Questions asked |
| `eka_errors_total{code}` | counter | Errors by code |
| `eka_embedding_duration_seconds{operation}` | histogram | Embedding time |
| `eka_retrieval_duration_seconds{retriever}` | histogram | Retrieval time |
| `eka_vector_search_duration_seconds` | histogram | Vector search time |
| `eka_llm_request_duration_seconds{provider,model}` | histogram | LLM latency |
| `eka_llm_tokens_total{model,kind}` | counter | LLM tokens (prompt/completion) |
| `eka_llm_cost_usd_total{model}` | counter | Estimated LLM cost |
| `eka_ingested_documents_total` / `eka_ingested_chunks_total` | counter | Ingestion volume |
| `process_cpu_seconds_total`, `process_resident_memory_bytes` | (default) | CPU & memory (Linux) |

Instrumentation lives at the infrastructure boundary (`eka.observability.metered`
decorators wired in the composition root), so the domain and application layers
never import Prometheus.

## Run locally

```bash
make run            # 1) API on :8000 exposing /metrics (keep it running)
make monitoring     # 2) start Prometheus (:9090) + Grafana (:3001)
# ... use the app, then:
make monitoring-down
```

- Prometheus: http://localhost:9090 (scrapes `host.docker.internal:8000/metrics`
  every 15s — the API must be running).
- Grafana: http://localhost:3001 (**admin / admin**) → **Dashboards → EKA →
  "Enterprise Knowledge Assistant"**. The dashboard is **auto-provisioned** (no
  manual import). Ask a few questions in the UI, wait ~15-30s, and the panels fill in.

### Two things to know

- **CPU / Memory panels are empty when the API runs on macOS/Windows.** The
  `process_*` series come from `prometheus_client`'s default collectors, which
  only work on **Linux** (i.e. when the API runs in Docker/Kubernetes). Every
  other panel (HTTP, questions, latency, tokens, cost, errors) works everywhere.
- **`LLM cost = $0` with local/free providers.** Cost is only recorded for priced
  models (OpenAI/Anthropic). With **Ollama** or the offline `extractive` provider,
  cost stays 0 — but the **tokens** panel still populates.

> The most useful panel is **"Pipeline p95 latency"**: it splits embedding vs
> retrieval vs LLM time, so you can see *where* a slow request spends its time
> (with Ollama, almost all of it is the LLM).

## Files

```
monitoring/
├── prometheus/prometheus.yml          # scrape config
└── grafana/
    ├── provisioning/datasources/...   # Prometheus datasource
    ├── provisioning/dashboards/...    # dashboard provider
    └── dashboards/eka.json            # the dashboard
```
