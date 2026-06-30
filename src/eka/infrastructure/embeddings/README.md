# Embedders

Implementations of the `Embedder` port.

| Embedder | Dependency | Use case |
|----------|-----------|----------|
| `HashingEmbedder` | none (stdlib) | Deterministic, offline dev/CI. Hashing trick + L2 normalisation. Not semantic. |
| `SentenceTransformerEmbedder` | `ml` extra (`sentence-transformers`) | Production semantic embeddings (default `all-MiniLM-L6-v2`). |

`HashingEmbedder` lets the entire RAG pipeline run without a model download, so
tests and local development need no GPU or large dependency. For real retrieval
quality, install the extra and use the semantic embedder:

```bash
pip install -e ".[ml]"
```

The heavy `sentence-transformers` import is **lazy** (inside `__init__`), so
importing this package never forces the dependency. CPU-bound encoding is
offloaded to a worker thread (`asyncio.to_thread`) to keep the event loop free.
