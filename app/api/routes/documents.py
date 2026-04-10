from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.security import require_permission
from app.schemas.schemas import DocumentOut, DocumentSearchParams
from app.services.document_service import (
    save_document,
    get_all_documents,
    get_document_by_id,
    delete_document,
    search_documents,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentOut, status_code=201)
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    company_name: str = Form(...),
    document_type: str = Form(...),
    db: Session = Depends(get_db),
    payload: dict = Depends(require_permission("upload_document")),
):
    """Upload a financial document (PDF, DOCX, or TXT)."""
    doc = save_document(
        db=db,
        file=file,
        title=title,
        company_name=company_name,
        document_type=document_type,
        uploader_id=payload["sub"],
    )
    return DocumentOut.from_orm_doc(doc)


@router.get("", response_model=list[DocumentOut])
def list_documents(
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("view_document")),
):
    """Retrieve all documents."""
    return [DocumentOut.from_orm_doc(d) for d in get_all_documents(db)]


@router.get("/search", response_model=list[DocumentOut])
def search_docs(
    title: Optional[str] = Query(None),
    company_name: Optional[str] = Query(None),
    document_type: Optional[str] = Query(None),
    uploaded_by: Optional[UUID] = Query(None),
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("view_document")),
):
    """Search documents by metadata fields."""
    params = DocumentSearchParams(
        title=title,
        company_name=company_name,
        document_type=document_type,
        uploaded_by=uploaded_by,
    )
    return [DocumentOut.from_orm_doc(d) for d in search_documents(db, params)]


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("view_document")),
):
    """Retrieve a single document by ID."""
    return DocumentOut.from_orm_doc(get_document_by_id(db, document_id))


@router.delete("/{document_id}")
def remove_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    _: dict = Depends(require_permission("delete_document")),
):
    """Delete a document and its stored file."""
    return delete_document(db, document_id)
