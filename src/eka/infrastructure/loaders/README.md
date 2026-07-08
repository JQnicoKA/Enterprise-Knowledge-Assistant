# Document loaders

Concrete implementations of the `DocumentLoader` port. Each loader turns a
`LoadRequest` into one or more `RawDocument`s (text + metadata).

| Loader | Source type(s) | Input | Library |
|--------|----------------|-------|---------|
| `MarkdownLoader` | `markdown`, `text` | `data` bytes | stdlib |
| `PdfLoader` | `pdf` | `data` bytes | **PyMuPDF** (`pdf` extra) → fallback `pypdf` |
| `DocxLoader` | `docx` | `data` bytes | `python-docx` |
| `WebLoader` | `web` | `uri` | `httpx` + stdlib HTML parser |
| `GithubLoader` | `github` | `uri` (owner/repo or URL) | `httpx` + `tarfile` |

## Dispatch

`LoaderRegistry` is itself a `DocumentLoader` (Composite pattern): it routes a
request to the first registered loader whose `supports()` returns `True`. The
ingestion use case depends only on the `DocumentLoader` port, never on a concrete
loader.

```python
registry = LoaderRegistry.default()
raws = await registry.load(LoadRequest(source_type=SourceType.MARKDOWN, data=b"# Hi"))
```

## Network isolation (testability)

`WebLoader` and `GithubLoader` perform I/O through the `HttpClient` protocol
(`http.py`). Tests inject a `FakeHttpClient` with canned responses, so the full
suite runs offline. `GithubLoader` downloads the repository tarball via the
GitHub API and extracts it in memory — **no `git` binary required**. Only files
with an allow-listed extension (`ALLOWED_EXTENSIONS`) are ingested.
