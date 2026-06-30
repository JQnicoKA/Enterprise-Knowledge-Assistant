# Vector store

`QdrantVectorStore` implements the `VectorStore` port on top of
[Qdrant](https://qdrant.tech/) via the async `qdrant-client`.

## Highlights

- **Self-sufficient payload:** each point stores the chunk content, location and
  full metadata, so a search returns ready-to-cite `ScoredChunk`s with no extra
  database round-trip.
- **Lazy collection bootstrap:** the collection is created on first use with the
  configured vector size and distance (cosine by default).
- **Metadata filtering:** `search(..., filters=...)` translates to Qdrant
  `FieldCondition` matches on payload fields.
- **Per-document deletion:** `delete_by_document` removes all points whose
  `document_id` payload matches.

## Construction

```python
# Production: connect to a running Qdrant
store = QdrantVectorStore.from_settings(settings, vector_size=embedder.dimension)

# Tests / local: in-memory, no server or Docker required
store = QdrantVectorStore.in_memory(collection="docs", vector_size=384)
```

The in-memory mode (`AsyncQdrantClient(location=":memory:")`) makes the
integration tests run fully offline.
