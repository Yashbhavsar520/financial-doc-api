from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ── Auth schemas ───────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: UUID
    email: str
    username: str
    is_active: bool
    created_at: datetime
    roles: List[str] = []

    model_config = {"from_attributes": True}


# ── Role / Permission schemas ──────────────────────────────────────────────────

class RoleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    permissions: Optional[List[str]] = []


class RoleOut(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    permissions: List[str] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class AssignRoleRequest(BaseModel):
    user_id: UUID
    role_name: str


# ── Document schemas ───────────────────────────────────────────────────────────

class DocumentOut(BaseModel):
    document_id: UUID
    title: str
    company_name: str
    document_type: str
    uploaded_by: Optional[UUID]
    created_at: datetime
    is_indexed: bool
    file_name: str
    file_size: Optional[str]

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_doc(cls, doc):
        return cls(
            document_id=doc.id,
            title=doc.title,
            company_name=doc.company_name,
            document_type=doc.document_type,
            uploaded_by=doc.uploaded_by,
            created_at=doc.created_at,
            is_indexed=doc.is_indexed,
            file_name=doc.file_name,
            file_size=doc.file_size,
        )


class DocumentSearchParams(BaseModel):
    title: Optional[str] = None
    company_name: Optional[str] = None
    document_type: Optional[str] = None
    uploaded_by: Optional[UUID] = None


# ── RAG schemas ────────────────────────────────────────────────────────────────

class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)


class RAGChunkResult(BaseModel):
    document_id: str
    document_title: str
    company_name: str
    document_type: str
    chunk_text: str
    score: float
    chunk_index: int


class RAGSearchResponse(BaseModel):
    query: str
    results: List[RAGChunkResult]
    total_retrieved: int


class RAGContextResponse(BaseModel):
    document_id: str
    title: str
    company_name: str
    chunks: List[str]
    total_chunks: int
