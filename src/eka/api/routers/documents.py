"""Document endpoints: ingest, list, fetch, delete and reindex."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Query, UploadFile, status

from eka.api.container import Container
from eka.api.deps import get_container, rate_limit, require_api_key
from eka.api.models import (
    DocumentList,
    DocumentResponse,
    IngestRequest,
    IngestResponse,
    to_document_response,
)
from eka.domain.ingestion.models import LoadRequest
from eka.domain.value_objects import DocumentId, SourceType
from eka.observability import record_ingestion

router = APIRouter(
    prefix="/documents",
    tags=["documents"],
    dependencies=[Depends(require_api_key), Depends(rate_limit)],
)


async def _ingest(container: Container, request: LoadRequest) -> IngestResponse:
    documents = await container.ingest_and_index(request)
    record_ingestion(len(documents), sum(doc.chunk_count for doc in documents))
    return IngestResponse(
        documents=[to_document_response(doc) for doc in documents],
        indexed=len(documents),
    )


@router.post(
    "",
    response_model=IngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a URI source (web/github) or inline text",
)
async def ingest_document(
    payload: IngestRequest, container: Container = Depends(get_container)
) -> IngestResponse:
    request = LoadRequest(
        source_type=payload.source_type,
        uri=payload.uri,
        data=payload.text.encode("utf-8") if payload.text else None,
        filename=payload.title,
        extra={**payload.extra, **({"tags": ",".join(payload.tags)} if payload.tags else {})},
    )
    return await _ingest(container, request)


@router.post(
    "/upload",
    response_model=IngestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest an uploaded file (PDF/DOCX/Markdown/text)",
)
async def upload_document(
    file: UploadFile,
    source_type: SourceType = Form(...),
    container: Container = Depends(get_container),
) -> IngestResponse:
    data = await file.read()
    request = LoadRequest(source_type=source_type, data=data, filename=file.filename)
    return await _ingest(container, request)


@router.get("", response_model=DocumentList, summary="List documents")
async def list_documents(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    container: Container = Depends(get_container),
) -> DocumentList:
    documents = await container.document_repository.list(limit=limit, offset=offset)
    return DocumentList(
        items=[to_document_response(doc) for doc in documents],
        limit=limit,
        offset=offset,
        count=len(documents),
    )


@router.get("/{document_id}", response_model=DocumentResponse, summary="Get a document")
async def get_document(
    document_id: str, container: Container = Depends(get_container)
) -> DocumentResponse:
    document = await container.document_repository.get(DocumentId.from_string(document_id))
    return to_document_response(document)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document and its vectors",
)
async def delete_document(document_id: str, container: Container = Depends(get_container)) -> None:
    doc_id = DocumentId.from_string(document_id)
    await container.document_repository.get(doc_id)  # 404 if absent
    await container.vector_store.delete_by_document(doc_id)
    await container.document_repository.delete(doc_id)
    await container.refresh_search_index()


@router.post(
    "/{document_id}/reindex",
    response_model=DocumentResponse,
    summary="Re-embed and re-index a document",
)
async def reindex_document(
    document_id: str, container: Container = Depends(get_container)
) -> DocumentResponse:
    document = await container.reindex(DocumentId.from_string(document_id))
    return to_document_response(document)


__all__ = ["router"]
