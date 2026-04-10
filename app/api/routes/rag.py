from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import require_permission
from app.schemas.schemas import RAGSearchRequest, RAGSearchResponse, RAGContextResponse
from app.services import rag_service

router = APIRouter(prefix="/rag", tags=["RAG – Semantic Search"])


@router.post("/index-document")
def index_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("rag_index")),
):
    """
    Extract text from a document, generate embeddings, and store them in
    the Qdrant vector database.
    """
    return rag_service.index_document(db, document_id)


@router.delete("/remove-document/{document_id}")
def remove_embeddings(
    document_id: UUID,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("rag_index")),
):
    """Remove all stored embeddings for a document."""
    return rag_service.remove_document_embeddings(db, document_id)


@router.post("/search", response_model=RAGSearchResponse)
def semantic_search(
    payload: RAGSearchRequest,
    _: dict = Depends(require_permission("rag_search")),
):
    """
    Perform semantic search over indexed financial documents.

    Pipeline:
      Query → Embedding → Vector Search (top-20) → Cross-Encoder Reranking → Top-K results
    """
    results = rag_service.semantic_search(payload.query, payload.top_k)
    return RAGSearchResponse(
        query=payload.query,
        results=results,
        total_retrieved=len(results),
    )


@router.get("/context/{document_id}", response_model=RAGContextResponse)
def get_context(
    document_id: UUID,
    _: dict = Depends(require_permission("rag_search")),
):
    """Retrieve all indexed chunks for a specific document in reading order."""
    data = rag_service.get_document_context(document_id)
    return RAGContextResponse(**data)
