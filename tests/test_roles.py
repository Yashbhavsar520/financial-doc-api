"""
Tests for /roles and /users endpoints
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.session import get_db, Base
from app.services.role_service import seed_roles_and_permissions, assign_role_to_user
from app.models.models import User

SQLALCHEMY_TEST_URL = "sqlite:///./test_roles.db"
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


@pytest.fixture(scope="module")
def admin_token(client):
    client.post(
        "/auth/register",
        json={"email": "roles_admin@test.com", "username": "roles_admin", "password": "adminpass1"},
    )
    db = TestingSession()
    user = db.query(User).filter(User.username == "roles_admin").first()
    assign_role_to_user(db, user.id, "Admin")
    db.close()
    resp = client.post("/auth/login", json={"username": "roles_admin", "password": "adminpass1"})
    return resp.json()["access_token"]


@pytest.fixture(scope="module")
def regular_user(client):
    resp = client.post(
        "/auth/register",
        json={"email": "basic@test.com", "username": "basicuser", "password": "basicpass1"},
    )
    data = resp.json()
    token_resp = client.post(
        "/auth/login", json={"username": "basicuser", "password": "basicpass1"}
    )
    return {"id": data["id"], "token": token_resp.json()["access_token"]}


# ── Tests ──────────────────────────────────────────────────────────────────────

def test_create_role(client, admin_token):
    response = client.post(
        "/roles/create",
        json={"name": "CustomRole", "description": "A test role", "permissions": ["view_document"]},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "CustomRole"
    assert "view_document" in data["permissions"]


def test_create_duplicate_role(client, admin_token):
    client.post(
        "/roles/create",
        json={"name": "DupRole"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = client.post(
        "/roles/create",
        json={"name": "DupRole"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 409


def test_assign_role_to_user(client, admin_token, regular_user):
    response = client.post(
        "/users/assign-role",
        json={"user_id": regular_user["id"], "role_name": "Auditor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200


def test_get_user_roles(client, admin_token, regular_user):
    # Ensure Auditor is assigned first
    client.post(
        "/users/assign-role",
        json={"user_id": regular_user["id"], "role_name": "Auditor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    response = client.get(
        f"/users/{regular_user['id']}/roles",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    assert "Auditor" in response.json()["roles"]


def test_get_user_permissions(client, admin_token, regular_user):
    response = client.get(
        f"/users/{regular_user['id']}/permissions",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    perms = response.json()["permissions"]
    assert isinstance(perms, list)


def test_role_management_requires_permission(client, regular_user):
    """A user without manage_roles cannot create roles."""
    response = client.post(
        "/roles/create",
        json={"name": "UnauthorizedRole"},
        headers={"Authorization": f"Bearer {regular_user['token']}"},
    )
    assert response.status_code == 403
