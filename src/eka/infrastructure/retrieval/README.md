# Retrieval

Implementations of the `Retriever` and `Reranker` ports.

```mermaid
flowchart LR
    Q[Query] --> H[HybridRetriever]
    H --> V[VectorRetriever]
    H --> B[BM25Retriever]
    V --> VS[(Qdrant)]
    B --> IDX[BM25Index in-memory]
    H -->|RRF fusion| C[Candidates]
    C --> R[Reranker: Lexical / CrossEncoder]
    R --> TOP[Top-k chunks]
```

| Component | Port | Notes |
|-----------|------|-------|
| `VectorRetriever` | `Retriever` | Embeds the query, queries the vector store. Honours metadata filters. |
| `BM25Retriever` | `Retriever` | In-memory Okapi BM25 (`bm25.py`), corpus from a `ChunkProvider`. Built lazily; call `refresh()` after ingestion. |
| `HybridRetriever` | `Retriever` | Fuses sub-retrievers with **Reciprocal Rank Fusion** (scale-free), runs them concurrently. |
| `LexicalReranker` | `Reranker` | Dependency-free token-overlap reranker (offline default). |
| `CrossEncoderReranker` | `Reranker` | Sentence-Transformers cross-encoder (`ml` extra), lazy import. |
| `RepositoryChunkProvider` | `ChunkProvider` | Supplies the BM25 corpus by paging the document repository. |

## Why RRF?

Dense (cosine, ~0–1) and sparse (BM25, unbounded) scores live on different
scales, so summing them is fragile. Reciprocal Rank Fusion combines *ranks*
(`sum 1/(k + rank)`), which is robust and is the de-facto standard for hybrid
search.

## Scaling note

The BM25 index is in-memory — fine for moderate corpora, tests and local dev. In
production the same `Retriever` port can be backed by OpenSearch/Elasticsearch or
Qdrant sparse vectors without changing the use cases.
