import os
import shutil
from uuid import UUID
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Document
from app.schemas.schemas import DocumentSearchParams

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "text/plain",
}

UPLOAD_PATH = Path(settings.UPLOAD_DIR)
UPLOAD_PATH.mkdir(parents=True, exist_ok=True)


def save_document(
    db: Session,
    file: UploadFile,
    title: str,
    company_name: str,
    document_type: str,
    uploader_id: UUID,
) -> Document:
    # Validate mime type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. Allowed: PDF, DOCX, TXT",
        )

    # Check size
    file.file.seek(0, 2)
    size_bytes = file.file.tell()
    file.file.seek(0)
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if size_bytes > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB} MB",
        )

    # Persist file
    dest = UPLOAD_PATH / f"{uploader_id}_{file.filename}"
    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    doc = Document(
        title=title,
        company_name=company_name,
        document_type=document_type,
        file_path=str(dest),
        file_name=file.filename,
        file_size=f"{size_bytes / 1024:.1f} KB",
        mime_type=file.content_type,
        uploaded_by=uploader_id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def get_all_documents(db: Session):
    return db.query(Document).order_by(Document.created_at.desc()).all()


def get_document_by_id(db: Session, document_id: UUID) -> Document:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


def delete_document(db: Session, document_id: UUID) -> dict:
    doc = get_document_by_id(db, document_id)
    # Remove file from disk
    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except OSError:
        pass
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully", "document_id": str(document_id)}


def search_documents(db: Session, params: DocumentSearchParams):
    query = db.query(Document)
    if params.title:
        query = query.filter(Document.title.ilike(f"%{params.title}%"))
    if params.company_name:
        query = query.filter(Document.company_name.ilike(f"%{params.company_name}%"))
    if params.document_type:
        query = query.filter(Document.document_type == params.document_type)
    if params.uploaded_by:
        query = query.filter(Document.uploaded_by == params.uploaded_by)
    return query.order_by(Document.created_at.desc()).all()
