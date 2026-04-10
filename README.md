# 📊 Financial Document Management API

> An AI-powered FastAPI backend for managing, storing, and semantically searching financial documents using RAG (Retrieval-Augmented Generation).

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue?logo=postgresql)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-red)
![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)
![JWT](https://img.shields.io/badge/Auth-JWT-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [API Endpoints](#-api-endpoints)
- [RAG Pipeline](#-rag-pipeline)
- [Role-Based Access Control](#-role-based-access-control)
- [Running Tests](#-running-tests)
- [Environment Variables](#-environment-variables)

---

## 🔍 Overview

This system helps organizations **store, manage, analyze, and retrieve financial documents** such as reports, invoices, and contracts using AI-powered semantic search.

Traditional search finds exact keyword matches. This system uses **AI embeddings** to understand the *meaning* behind text — so searching *"financial risk"* returns documents about *"debt ratio"*, *"loan defaults"*, and *"credit exposure"* even without those exact words.

---

## ✨ Features

- 🔐 **JWT Authentication** — Secure register/login with bcrypt password hashing
- 👥 **Role-Based Access Control (RBAC)** — Admin, Financial Analyst, Auditor, Client roles
- 📁 **Document Management** — Upload PDF, DOCX, TXT files with metadata
- 🤖 **RAG Pipeline** — AI-powered document indexing and semantic search
- 🔁 **Two-Stage Retrieval** — Vector search (top-20) + Cross-encoder reranking (top-5)
- 🐳 **Docker Ready** — One command to spin up the full stack
- ✅ **Automated Tests** — Pytest test suite covering auth, documents, and roles

---

## 🛠 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| API Framework | **FastAPI** | High-performance REST API with auto docs |
| Database | **PostgreSQL** | Stores users, roles, document metadata |
| ORM | **SQLAlchemy 2.0** | Python-to-SQL mapping |
| Migrations | **Alembic** | Database schema version control |
| Authentication | **JWT + bcrypt** | Secure stateless auth |
| Vector Store | **Qdrant** | Stores and searches AI embeddings |
| Embeddings | **sentence-transformers** | `all-MiniLM-L6-v2` — converts text to vectors |
| Reranker | **CrossEncoder** | `ms-marco-MiniLM-L-6-v2` — improves result accuracy |
| PDF Extraction | **PyMuPDF** | Extracts text from PDF files |
| DOCX Extraction | **python-docx** | Extracts text from Word documents |
| Containerization | **Docker + Compose** | Runs all services together |

---

## 📁 Project Structure

```
financial_doc_api/
│
├── app/
│   ├── main.py                    # FastAPI app entry point
│   ├── api/
│   │   └── routes/
│   │       ├── auth.py            # /auth/register, /auth/login
│   │       ├── documents.py       # Document CRUD + metadata search
│   │       ├── roles.py           # Role and permission management
│   │       └── rag.py             # RAG index, semantic search, context
│   ├── core/
│   │   ├── config.py              # Settings loaded from .env
│   │   └── security.py            # JWT, bcrypt, permission dependencies
│   ├── db/
│   │   └── session.py             # SQLAlchemy engine and session
│   ├── models/
│   │   └── models.py              # ORM models: User, Role, Permission, Document
│   ├── schemas/
│   │   └── schemas.py             # Pydantic request/response models
│   └── services/
│       ├── auth_service.py        # Register and login business logic
│       ├── role_service.py        # RBAC seeding and management
│       ├── document_service.py    # File upload, CRUD, metadata search
│       └── rag_service.py         # Text extraction, chunking, embedding, reranking
│
├── alembic/                       # Database migrations
│   └── versions/
│       └── 0001_initial_schema.py
├── tests/
│   ├── test_auth.py
│   ├── test_documents.py
│   └── test_roles.py
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── alembic.ini
├── pytest.ini
├── .env.example
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- [Python 3.11+](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [Git](https://git-scm.com/downloads)

---

### Option A — Docker Compose (Recommended)

Runs API + PostgreSQL + Qdrant with a single command.

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/financial-doc-api.git
cd financial-doc-api

# 2. Set up environment
cp .env.example .env
# Edit .env and set your DATABASE_URL password

# 3. Start everything
docker-compose up --build

# API is live at http://localhost:8000
# Swagger docs at http://localhost:8000/docs
```

---

### Option B — Local Development

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/financial-doc-api.git
cd financial-doc-api

# 2. Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your PostgreSQL credentials

# 5. Start PostgreSQL and Qdrant via Docker
docker-compose up -d postgres qdrant

# 6. Create the database
python -c "import psycopg2; conn = psycopg2.connect(dbname='postgres', user='postgres', password='YOUR_PASSWORD', host='localhost'); conn.autocommit = True; conn.cursor().execute('CREATE DATABASE financial_docs'); conn.close(); print('Database created!')"

# 7. Run database migrations
alembic upgrade head

# 8. Start the API
uvicorn app.main:app --reload
```

Visit **http://localhost:8000/docs** for the interactive Swagger UI.

---

## 📡 API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/register` | Register a new user |
| `POST` | `/auth/login` | Login and receive JWT token |

**Register example:**
```json
POST /auth/register
{
  "email": "analyst@company.com",
  "username": "analyst1",
  "password": "securepass123"
}
```

**Login example:**
```json
POST /auth/login
{
  "username": "analyst1",
  "password": "securepass123"
}
```
Returns:
```json
{ "access_token": "eyJ...", "token_type": "bearer" }
```

Use the token in all subsequent requests:
```
Authorization: Bearer <access_token>
```

---

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/documents/upload` | Upload a financial document |
| `GET` | `/documents` | List all documents |
| `GET` | `/documents/{document_id}` | Get document by ID |
| `DELETE` | `/documents/{document_id}` | Delete a document |
| `GET` | `/documents/search` | Search documents by metadata |

**Upload (multipart/form-data):**
```
POST /documents/upload
file:          invoice.pdf
title:         Q3 Invoice
company_name:  Acme Corp
document_type: invoice        # invoice | report | contract | agreement | other
```

**Metadata search:**
```
GET /documents/search?title=Q3&company_name=Acme&document_type=report
```

---

### Role Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/roles/create` | Create a new role |
| `POST` | `/users/assign-role` | Assign a role to a user |
| `GET` | `/users/{id}/roles` | Get roles assigned to a user |
| `GET` | `/users/{id}/permissions` | Get all permissions of a user |

---

### RAG — Semantic Search

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/rag/index-document` | Generate and store document embeddings |
| `DELETE` | `/rag/remove-document/{id}` | Remove document embeddings |
| `POST` | `/rag/search` | Perform semantic search |
| `GET` | `/rag/context/{document_id}` | Retrieve all chunks for a document |

**Semantic search example:**
```json
POST /rag/search
{
  "query": "financial risk related to high debt ratio",
  "top_k": 5
}
```

**Response:**
```json
{
  "query": "financial risk related to high debt ratio",
  "results": [
    {
      "document_id": "uuid-here",
      "document_title": "Annual Report 2023",
      "company_name": "Acme Corp",
      "document_type": "report",
      "chunk_text": "The company's debt-to-equity ratio increased significantly...",
      "score": 0.8923,
      "chunk_index": 4
    }
  ],
  "total_retrieved": 5
}
```

---

## 🤖 RAG Pipeline

The complete AI pipeline for document indexing and retrieval:

```
📄 Document Upload
        │
        ▼
📝 Text Extraction
   PDF  → PyMuPDF
   DOCX → python-docx
   TXT  → direct read
        │
        ▼
✂️  Chunking
   500-word chunks
   50-word overlap
        │
        ▼
🔢 Embedding Generation
   sentence-transformers/all-MiniLM-L6-v2
   384-dimensional vectors
        │
        ▼
🗄️  Qdrant Vector Store
   Stored with metadata payload


━━━━━━━━━━━━━━━━━━━━━━━━━━
       RETRIEVAL
━━━━━━━━━━━━━━━━━━━━━━━━━━

🔍 User Query
        │
        ▼
🔢 Query Embedding
        │
        ▼
⚡ Qdrant Vector Search
   Top-20 candidates (cosine similarity)
        │
        ▼
🎯 Cross-Encoder Reranking
   ms-marco-MiniLM-L-6-v2
   Reads query + chunk together
        │
        ▼
✅ Top-5 Most Relevant Chunks
```

**Why two stages?**
- Vector search is **fast** but approximate — narrows millions of chunks to 20
- Cross-encoder is **accurate** but slow — picks the best 5 from 20
- Combined: you get both **speed and precision**

---

## 👥 Role-Based Access Control

Four default roles are automatically seeded on startup:

| Role | Permissions |
|------|-------------|
| **Admin** | Full access — all operations |
| **Financial Analyst** | Upload, edit, view documents + RAG index/search |
| **Auditor** | Review, view documents + RAG search |
| **Client** | View documents only |

### How it works

Every endpoint is protected by a permission guard:

```python
@router.post("/documents/upload")
def upload(payload = Depends(require_permission("upload_document"))):
    ...
```

The JWT token contains the user's permissions. If the required permission is missing, the API returns `403 Forbidden`.

### Permission list

| Permission | Description |
|-----------|-------------|
| `full_access` | Unrestricted access (Admin) |
| `upload_document` | Upload new documents |
| `edit_document` | Edit document metadata |
| `delete_document` | Delete documents |
| `view_document` | View document content |
| `review_document` | Review and annotate |
| `manage_roles` | Create and assign roles |
| `rag_index` | Trigger RAG indexing |
| `rag_search` | Perform semantic search |

---

## 🧪 Running Tests

Tests use **SQLite in-memory** — no PostgreSQL needed.

```bash
# Run all tests
pytest -v

# Run specific test files
pytest tests/test_auth.py -v
pytest tests/test_documents.py -v
pytest tests/test_roles.py -v
```

---

## ⚙️ Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# Application
APP_NAME=Financial Document Management API
APP_VERSION=1.0.0
DEBUG=False
SECRET_KEY=your-super-secret-key-min-32-characters-long
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Database
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/financial_docs

# Qdrant Vector DB
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION=financial_documents

# Embeddings
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# File Upload
UPLOAD_DIR=uploads
MAX_FILE_SIZE_MB=50
```

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | required | JWT signing secret (min 32 chars) |
| `DATABASE_URL` | — | PostgreSQL connection string |
| `QDRANT_HOST` | `localhost` | Qdrant server host |
| `QDRANT_PORT` | `6333` | Qdrant server port |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | HuggingFace embedding model |
| `MAX_FILE_SIZE_MB` | `50` | Max upload file size |

---

## 📖 Interactive API Docs

Once the server is running:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## 🗄️ Database Schema

```
users ──────────────── user_roles ──────────── roles
  id                     user_id                 id
  email                  role_id                 name
  username                                       description
  hashed_password                                │
  is_active                              role_permissions
  created_at                                     role_id
  │                                              permission_id
  │                                              │
  └── documents                          permissions
        id                                       id
        title                                    name
        company_name                             description
        document_type
        file_path
        uploaded_by → users.id
        is_indexed
        created_at
```

---

## 📄 License

This project is licensed under the MIT License.

---

## 👤 Author

Built as part of the Nimap AI & ML Assignment.
