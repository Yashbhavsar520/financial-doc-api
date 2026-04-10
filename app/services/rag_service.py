"""
RAG Service
-----------
Pipeline:
  Document → Text Extraction → Chunking → Embeddings → Qdrant

Retrieval:
  Query → Embedding → Qdrant Vector Search (top-20) → Reranking → Top-5
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Tuple
from uuid import UUID

import fitz  # PyMuPDF
from docx import Document as DocxDocument
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from sentence_transformers import SentenceTransformer, CrossEncoder
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Document
from app.schemas.schemas import RAGChunkResult

logger = logging.getLogger(__name__)

# ── Singleton resources ────────────────────────────────────────────────────────

_embedder: SentenceTransformer | None = None
_reranker: CrossEncoder | None = None
_qdrant: QdrantClient | None = None


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
        _embedder = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _embedder


def get_reranker() -> CrossEncoder:
    global _reranker
    if _reranker is None:
        logger.info("Loading cross-encoder reranker")
        _reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    return _reranker


def get_qdrant() -> QdrantClient:
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        _ensure_collection(_qdrant)
    return _qdrant


def _ensure_collection(client: QdrantClient) -> None:
    """Create Qdrant collection if it does not exist yet."""
    collections = [c.name for c in client.get_collections().collections]
    if settings.QDRANT_COLLECTION not in collections:
        embedder = get_embedder()
        vector_size = embedder.get_sentence_embedding_dimension()
        client.create_collection(
            collection_name=settings.QDRANT_COLLECTION,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        logger.info("Created Qdrant collection '%s'", settings.QDRANT_COLLECTION)


# ── Text extraction ────────────────────────────────────────────────────────────

def extract_text(file_path: str, mime_type: str) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if mime_type == "application/pdf":
        return _extract_pdf(file_path)
    elif mime_type in (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ):
        return _extract_docx(file_path)
    else:  # plain text
        return path.read_text(encoding="utf-8", errors="ignore")


def _extract_pdf(file_path: str) -> str:
    texts = []
    with fitz.open(file_path) as doc:
        for page in doc:
            texts.append(page.get_text("text"))
    return "\n".join(texts)


def _extract_docx(file_path: str) -> str:
    doc = DocxDocument(file_path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


# ── Chunking ───────────────────────────────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Semantic chunking by sentence-aware sliding window.
    chunk_size and overlap are in *words* (not tokens) for simplicity.
    """
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk.strip())
        if end == len(words):
            break
        start += chunk_size - overlap
    return [c for c in chunks if len(c) > 30]  # discard tiny fragments


# ── Indexing ───────────────────────────────────────────────────────────────────

def index_document(db: Session, document_id: UUID) -> dict:
    doc: Document = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        return {"error": "Document not found"}

    try:
        text = extract_text(doc.file_path, doc.mime_type or "text/plain")
    except Exception as exc:
        logger.error("Text extraction failed for %s: %s", document_id, exc)
        return {"error": str(exc)}

    chunks = chunk_text(text)
    if not chunks:
        return {"error": "No extractable text found in document"}

    embedder = get_embedder()
    vectors = embedder.encode(chunks, show_progress_bar=False).tolist()

    qdrant = get_qdrant()
    points = [
        PointStruct(
            id=_chunk_point_id(document_id, idx),
            vector=vector,
            payload={
                "document_id": str(document_id),
                "document_title": doc.title,
                "company_name": doc.company_name,
                "document_type": doc.document_type,
                "chunk_text": chunk,
                "chunk_index": idx,
            },
        )
        for idx, (chunk, vector) in enumerate(zip(chunks, vectors))
    ]
    qdrant.upsert(collection_name=settings.QDRANT_COLLECTION, points=points)

    doc.is_indexed = True
    db.commit()

    return {
        "document_id": str(document_id),
        "chunks_indexed": len(chunks),
        "message": "Document indexed successfully",
    }


def remove_document_embeddings(db: Session, document_id: UUID) -> dict:
    qdrant = get_qdrant()
    qdrant.delete(
        collection_name=settings.QDRANT_COLLECTION,
        points_selector=Filter(
            must=[FieldCondition(key="document_id", match=MatchValue(value=str(document_id)))]
        ),
    )
    doc: Document = db.query(Document).filter(Document.id == document_id).first()
    if doc:
        doc.is_indexed = False
        db.commit()
    return {"message": "Embeddings removed", "document_id": str(document_id)}


# ── Retrieval + Reranking ──────────────────────────────────────────────────────

def semantic_search(query: str, top_k: int = 5) -> List[RAGChunkResult]:
    embedder = get_embedder()
    query_vector = embedder.encode(query).tolist()

    qdrant = get_qdrant()
    # Retrieve top-20 candidates
    hits = qdrant.search(
        collection_name=settings.QDRANT_COLLECTION,
        query_vector=query_vector,
        limit=20,
        with_payload=True,
    )

    if not hits:
        return []

    # Rerank using cross-encoder
    reranker = get_reranker()
    pairs: List[Tuple[str, str]] = [(query, h.payload["chunk_text"]) for h in hits]
    scores = reranker.predict(pairs).tolist()

    ranked = sorted(zip(hits, scores), key=lambda x: x[1], reverse=True)
    top = ranked[:top_k]

    return [
        RAGChunkResult(
            document_id=hit.payload["document_id"],
            document_title=hit.payload["document_title"],
            company_name=hit.payload["company_name"],
            document_type=hit.payload["document_type"],
            chunk_text=hit.payload["chunk_text"],
            score=round(float(score), 4),
            chunk_index=hit.payload["chunk_index"],
        )
        for hit, score in top
    ]


def get_document_context(document_id: UUID) -> dict:
    qdrant = get_qdrant()
    results = qdrant.scroll(
        collection_name=settings.QDRANT_COLLECTION,
        scroll_filter=Filter(
            must=[FieldCondition(key="document_id", match=MatchValue(value=str(document_id)))]
        ),
        limit=500,
        with_payload=True,
    )
    points = results[0]
    if not points:
        return {"document_id": str(document_id), "chunks": [], "total_chunks": 0}

    # Sort by chunk_index to preserve reading order
    points.sort(key=lambda p: p.payload.get("chunk_index", 0))
    first = points[0].payload

    return {
        "document_id": str(document_id),
        "title": first.get("document_title", ""),
        "company_name": first.get("company_name", ""),
        "chunks": [p.payload["chunk_text"] for p in points],
        "total_chunks": len(points),
    }


# ── Helpers ────────────────────────────────────────────────────────────────────

def _chunk_point_id(document_id: UUID, chunk_idx: int) -> int:
    """Generate a deterministic integer point ID from document UUID + chunk index."""
    import hashlib
    raw = f"{document_id}-{chunk_idx}"
    return int(hashlib.md5(raw.encode()).hexdigest()[:15], 16)
