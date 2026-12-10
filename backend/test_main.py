from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app
from database import Base, get_db, TenantRow, UserRow, TicketRow
from auth import Identity, issue_token

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset(tmp_path, monkeypatch):
    monkeypatch.setenv('JWT_SECRET', 'synthetic-test-key-' * 3)
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    identities = [Identity(user_id=str(uuid4()), tenant_id=str(uuid4()), role=role) for role in ("agent", "admin")]
    with factory.begin() as db:
        for identity in identities:
            db.add(TenantRow(id=identity.tenant_id, name="Synthetic company"))
        db.flush()
        for i, identity in enumerate(identities):
            db.add(UserRow(id=identity.user_id, tenant_id=identity.tenant_id, email=f"user{i}@example.test", password_hash="unused", role=identity.role, active=True))
        db.add(TicketRow(id=str(uuid4()), title="Legacy", description="Unassigned", priority="low", status="open"))
    client.headers["Authorization"] = "Bearer " + issue_token(identities[0])
    def override():
        with factory() as session:
            yield session
    app.dependency_overrides[get_db] = override
    yield identities
    client.headers.pop('Authorization', None)
    app.dependency_overrides.clear()
    engine.dispose()

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_ticket_lifecycle():
    response = client.post("/tickets", json={"title": "Login error", "description": "Demo account cannot log in"})
    assert response.status_code == 201
    ticket = response.json()
    path = "/tickets/" + ticket["id"]
    assert client.get(path).json() == ticket
    assert client.get("/tickets").json() == [ticket]
    assert client.patch(path, json={"status": "resolved"}).json()["status"] == "resolved"
    assert client.get(path).json()["status"] == "resolved"

def test_invalid_ticket():
    assert client.post("/tickets", json={"title": "", "description": "Demo"}).status_code == 422

def test_missing_ticket():
    assert client.get("/tickets/" + str(uuid4())).status_code == 404

def test_invalid_status():
    ticket = client.post("/tickets", json={"title": "Demo", "description": "Demo"}).json()
    assert client.patch("/tickets/" + ticket["id"], json={"status": "invalid"}).status_code == 422

def test_anonymous_access():
    anonymous = TestClient(app)
    assert anonymous.get("/tickets").status_code == 401
    assert anonymous.post("/tickets", json={"title": "Demo", "description": "Demo"}).status_code == 401
    path = "/tickets/" + str(uuid4())
    assert anonymous.get(path).status_code == 401
    assert anonymous.patch(path, json={"status": "resolved"}).status_code == 401

def test_tenant_isolation(reset):
    ticket = client.post("/tickets", json={"title": "Private demo", "description": "Demo", "tenant_id": reset[1].tenant_id}).json()
    path = "/tickets/" + ticket["id"]
    other = {"Authorization": "Bearer " + issue_token(reset[1])}
    assert client.get("/tickets", headers=other).json() == []
    assert client.get(path, headers=other).status_code == 404
    assert client.patch(path, headers=other, json={"status": "resolved"}).status_code == 404
    assert client.get(path).json()["status"] == "open"
