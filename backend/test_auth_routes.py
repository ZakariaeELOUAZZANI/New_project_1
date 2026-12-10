from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from auth import hash_password
from database import Base, TenantRow, UserRow, get_db
from main import app

@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "synthetic-test-key-" * 3)
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    tenant = str(uuid4())
    user = str(uuid4())
    with factory.begin() as db:
        db.add(TenantRow(id=tenant, name="Demo"))
        db.flush()
        db.add(UserRow(id=user, tenant_id=tenant, email="agent@example.test", password_hash=hash_password("demo-password-123"), role="agent", active=True))
    def override():
        with factory() as db:
            yield db
    app.dependency_overrides[get_db] = override
    yield TestClient(app), factory, user
    app.dependency_overrides.clear()
    engine.dispose()

def test_login_and_me(setup):
    client, _, user = setup
    result = client.post("/auth/login", json={"email": "agent@example.test", "password": "demo-password-123"})
    assert result.status_code == 200
    headers = {"Authorization": "Bearer " + result.json()["access_token"]}
    assert client.get("/auth/me", headers=headers).json()["user_id"] == user

def test_invalid_credentials(setup):
    client, _, _ = setup
    assert client.post("/auth/login", json={"email": "agent@example.test", "password": "wrong"}).status_code == 401
    assert client.get("/auth/me").status_code == 401

def test_disabled_user(setup):
    client, factory, user = setup
    token = client.post("/auth/login", json={"email": "agent@example.test", "password": "demo-password-123"}).json()["access_token"]
    with factory.begin() as db:
        db.get(UserRow, user).active = False
    assert client.get("/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
