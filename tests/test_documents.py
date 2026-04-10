"""
Tests for /documents endpoints
"""
import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.session import get_db, Base
from app.services.role_service import seed_roles_and_permissions

SQLALCHEMY_TEST_URL = "sqlite:///./test_docs.db"
engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    seed_roles_and_permissions(db)
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def client():
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _register_and_login(client, email, username, password="password123"):
    client.post(
        "/auth/register",
        json={"email": email, "username": username, "password": password},
    )
    resp = client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )
    return resp.json()["access_token"]


def _assign_role(client, token, user_id, role_name):
    client.post(
        "/users/assign-role",
        json={"user_id": user_id, "role_name": role_name},
        headers={"Authorization": f"Bearer {token}"},
    )


@pytest.fixture(scope="module")
def admin_token(client):
    token = _register_and_login(client, "admin@docs.com", "docadmin")
    # Get user id
    from app.db.session import SessionLocal
    from app.models.models import User
    db = TestingSession()
    user = db.query(User).filter(User.username == "docadmin").first()
    db.close()
    # Assign Admin role via DB directly (chicken-and-egg: no one has manage_roles yet)
    from app.services.role_service import assign_role_to_user
    db = TestingSession()
    assign_role_to_user(db, user.id, "Admin")
    db.close()
    # Re-login to get token with permissions baked in
    resp = client.post("/auth/login", json={"username": "docadmin", "password": "password123"})
    return resp.json()["access_token"]


@pytest.fixture(scope="module")
def analyst_token(client, admin_token):
    token = _register_and_login(client, "analyst@docs.com", "docanalyst")
    from app.models.models import User
    db = TestingSession()
    user = db.query(User).filter(User.username == "docanalyst").first()
    db.close()
    client.post(
        "/users/assign-role",
        json={"user_id": str(user.id), "role_name": "Financial Analyst"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    resp = client.post("/auth/login", json={"username": "docanalyst", "password": "password123"})
    return resp.json()["access_token"]


def _fake_pdf():
    return io.BytesIO(b"%PDF-1.4 fake pdf content for testing purposes only")


# ── Tests ──────────────────────────────────────────────────────────────────────

def test_upload_document(client, analyst_token):
    response = client.post(
        "/documents/upload",
        data={
            "title": "Q3 Financial Report",
            "company_name": "Acme Corp",
            "document_type": "report",
        },
        files={"file": ("report.pdf", _fake_pdf(), "application/pdf")},
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Q3 Financial Report"
    assert data["company_name"] == "Acme Corp"
    assert data["document_type"] == "report"
    assert "document_id" in data


def test_list_documents(client, analyst_token):
    response = client.get(
        "/documents",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_document_by_id(client, analyst_token):
    # Upload first
    upload_resp = client.post(
        "/documents/upload",
        data={
            "title": "Invoice #001",
            "company_name": "Beta Ltd",
            "document_type": "invoice",
        },
        files={"file": ("invoice.pdf", _fake_pdf(), "application/pdf")},
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    doc_id = upload_resp.json()["document_id"]

    response = client.get(
        f"/documents/{doc_id}",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 200
    assert response.json()["document_id"] == doc_id


def test_get_nonexistent_document(client, analyst_token):
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.get(
        f"/documents/{fake_id}",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 404


def test_search_documents_by_title(client, analyst_token):
    response = client.get(
        "/documents/search?title=Q3",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 200
    results = response.json()
    assert all("Q3" in d["title"] for d in results)


def test_search_documents_by_type(client, analyst_token):
    response = client.get(
        "/documents/search?document_type=invoice",
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert response.status_code == 200
    assert all(d["document_type"] == "invoice" for d in response.json())


def test_delete_document(client, admin_token):
    upload_resp = client.post(
        "/documents/upload",
        data={
            "title": "To Delete",
            "company_name": "Delete Corp",
            "document_type": "contract",
        },
        files={"file": ("delete_me.pdf", _fake_pdf(), "application/pdf")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    doc_id = upload_resp.json()["document_id"]

    del_resp = client.delete(
        f"/documents/{doc_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert del_resp.status_code == 200

    # Confirm it's gone
    get_resp = client.get(
        f"/documents/{doc_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert get_resp.status_code == 404


def test_upload_requires_auth(client):
    response = client.post(
        "/documents/upload",
        data={"title": "Unauth", "company_name": "None", "document_type": "report"},
        files={"file": ("f.pdf", _fake_pdf(), "application/pdf")},
    )
    assert response.status_code == 401
