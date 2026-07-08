# Architecture

Enterprise Knowledge Assistant (EKA) follows **Clean Architecture**. Dependencies
point inward only: outer layers depend on inner layers, never the reverse. The
domain has zero framework dependencies, which keeps business rules testable and
durable as infrastructure choices evolve.

## Layers

```mermaid
flowchart TD
    subgraph API["api  (FastAPI)"]
        R[Routers]
        M[Middleware]
        E[Error handlers]
    end
    subgraph APP["application  (use cases)"]
        UC[Use cases / services]
    end
    subgraph DOM["domain  (business core)"]
        ENT[Entities & value objects]
        PORT[Ports / interfaces]
    end
    subgraph INFRA["infrastructure  (adapters)"]
        DB[(PostgreSQL)]
        VEC[(Qdrant)]
        CACHE[(Redis)]
        LLM[LLM / Embeddings]
    end
    CORE["core  (config · logging · errors)"]

    API --> APP --> DOM
    INFRA -.implements.-> PORT
    API -.uses.-> CORE
    APP -.uses.-> CORE
    INFRA -.uses.-> CORE
```

The dependency rule: `api → application → domain`. `infrastructure` depends on
`domain` (it *implements* the ports declared there) and is injected at the
composition root (`api.app.create_app`). `core` holds cross-cutting concerns and
may be used by any layer.

## Module responsibilities

| Module | Responsibility | Status |
|--------|----------------|--------|
| `eka.core` | Config, structured logging, exception hierarchy | ✅ Step 1 |
| `eka.api` | HTTP delivery: app factory, composition root (`Container`), routers, security, middleware, errors | ✅ Steps 1, 8 |
| `eka.domain` | Entities, value objects, ports, domain services, ingestion (cleaning/chunking) | ✅ Steps 2, 4 |
| `eka.application` | Use cases (ask, ingest, index), DTOs, prompts | ✅ Steps 2, 4, 5 |
| `eka.infrastructure` | DB, Redis cache, loaders, embedders, Qdrant, retrieval, LLM adapters (OpenAI/Anthropic/Ollama/offline) | ✅ Steps 3, 4, 5, 6, 7 |

## Ingestion pipeline (step 4)

```mermaid
flowchart LR
    REQ[LoadRequest] --> REG[LoaderRegistry]
    REG -->|dispatch by source_type| L[PDF / DOCX / MD / Web / GitHub loader]
    L --> RAW[RawDocument: text + metadata]
    RAW --> CLEAN[TextCleaner]
    CLEAN --> CHUNK[RecursiveCharacterChunker]
    CHUNK --> DOC[Document + Chunks PENDING]
    DOC --> REPO[(DocumentRepository)]
```

`IngestDocumentUseCase` depends only on the `DocumentLoader`, `Chunker` and
`DocumentRepository` ports. Network I/O (Web/GitHub) sits behind an `HttpClient`
seam, so the whole pipeline is unit-tested offline. Documents stay `PENDING`
until embedding + vector indexing (step 5).

## RAG domain model (step 2)

```mermaid
classDiagram
    class Document {
        +DocumentId id
        +SourceType source_type
        +DocumentStatus status
        +list~Chunk~ chunks
        +mark_processing()
        +mark_indexed()
        +mark_failed(reason)
        +add_chunk(chunk)
    }
    class Chunk {
        +ChunkId id
        +str content
        +Embedding? embedding
    }
    class ScoredChunk { +float score }
    class Answer { +list~Citation~ citations; +float confidence }
    Document "1" o-- "*" Chunk
    ScoredChunk --> Chunk
    Answer --> Citation

    class Retriever { <<port>> +retrieve(Query) }
    class Reranker { <<port>> +rerank(Query, candidates) }
    class LLM { <<port>> +generate(prompt, system) }
    class Embedder { <<port>> +embed_query(text) }
    class VectorStore { <<port>> +search(embedding) }
    class DocumentRepository { <<port>> +add(Document) }
    class AskQuestionUseCase
    AskQuestionUseCase ..> Retriever
    AskQuestionUseCase ..> Reranker
    AskQuestionUseCase ..> LLM
```

The `AskQuestionUseCase` depends only on ports, so it runs against in-memory
fakes in unit tests and against real adapters (Qdrant, OpenAI…) in production —
without any code change. This is the Dependency Inversion Principle paying off.

## Request lifecycle (step 1)

```mermaid
sequenceDiagram
    participant C as Client
    participant MW as RequestContextMiddleware
    participant H as Health router
    C->>MW: GET /health
    MW->>MW: bind request_id (contextvars)
    MW->>H: dispatch
    H-->>MW: HealthResponse
    MW-->>C: 200 + X-Request-ID + X-Response-Time-ms
    Note over MW: emits one structured access log line
```

## Cross-cutting concerns

* **Configuration** — `pydantic-settings`, 12-factor, validated at startup
  (fail-fast). Nested via `EKA_<GROUP>__<KEY>`.
* **Logging** — `structlog`; JSON in production, console in dev; `request_id`
  propagated through `contextvars`.
* **Errors** — single `EKAError` hierarchy mapped to a stable `ErrorResponse`
  envelope by the API layer.

## Design principles

* **SOLID** — ports (interfaces) isolate the domain from frameworks; adapters are
  swappable (Dependency Inversion).
* **DRY** — shared concerns centralised in `core` and `api.schemas`.
* **Testability** — the app factory and cached settings make every layer easy to
  instantiate in isolation.

## Deployment

See [`docs/deployment.md`](deployment.md) for topology and the build/release
flow. In short: multi-stage non-root Docker images (API + frontend), a full
`docker compose` stack (profiles for `app`/`monitoring`), Kubernetes manifests
and a parametrised Helm chart under [`deploy/`](../deploy/), and GitHub Actions
for CI (backend + frontend + `helm lint`) and tagged-release image build/push +
`helm upgrade`.
