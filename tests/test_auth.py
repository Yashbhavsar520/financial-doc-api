"""
Tests for /auth endpoints
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.session import get_db, Base
from app.services.role_service import seed_roles_and_permissions

SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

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


# ── Tests ──────────────────────────────────────────────────────────────────────

def test_register_user(client):
    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "username": "testuser", "password": "securepass123"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["username"] == "testuser"
    assert "id" in data


def test_register_duplicate_email(client):
    client.post(
        "/auth/register",
        json={"email": "dup@example.com", "username": "dupuser1", "password": "securepass123"},
    )
    response = client.post(
        "/auth/register",
        json={"email": "dup@example.com", "username": "dupuser2", "password": "securepass123"},
    )
    assert response.status_code == 409


def test_register_duplicate_username(client):
    client.post(
        "/auth/register",
        json={"email": "unique1@example.com", "username": "sameuser", "password": "securepass123"},
    )
    response = client.post(
        "/auth/register",
        json={"email": "unique2@example.com", "username": "sameuser", "password": "securepass123"},
    )
    assert response.status_code == 409


def test_login_success(client):
    client.post(
        "/auth/register",
        json={"email": "login@example.com", "username": "loginuser", "password": "mypassword1"},
    )
    response = client.post(
        "/auth/login",
        json={"username": "loginuser", "password": "mypassword1"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client):
    client.post(
        "/auth/register",
        json={"email": "fail@example.com", "username": "failuser", "password": "correctpass1"},
    )
    response = client.post(
        "/auth/login",
        json={"username": "failuser", "password": "wrongpass"},
    )
    assert response.status_code == 401


def test_login_nonexistent_user(client):
    response = client.post(
        "/auth/login",
        json={"username": "ghost", "password": "anything"},
    )
    assert response.status_code == 401
