from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import drafts
from auth import Identity, issue_token
from database import Base, ResponseDraft, TenantRow, UserRow, get_db
from main import app

original_get_model = drafts.get_model


class FakeModel:
    def __init__(self):
        self.calls = 0

    def generate(self, system, prompt):
        self.calls += 1
        if self.calls == 1:
            return "Possible upstream latency."
        return '{"reply":"Please provide request timestamps.","citations":[]}'


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "synthetic-test-secret-" * 3)
    engine = create_engine(f"sqlite:///{tmp_path / 'drafts.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    tenant_a, tenant_b = str(uuid4()), str(uuid4())
    agent = Identity(user_id=str(uuid4()), tenant_id=tenant_a, role="agent")
    admin = Identity(user_id=str(uuid4()), tenant_id=tenant_a, role="admin")
    outsider = Identity(user_id=str(uuid4()), tenant_id=tenant_b, role="admin")
    with factory.begin() as db:
        db.add_all([TenantRow(id=tenant_a, name="Demo A"), TenantRow(id=tenant_b, name="Demo B")])
        db.flush()
        for i, identity in enumerate((agent, admin, outsider)):
            db.add(UserRow(id=identity.user_id, tenant_id=identity.tenant_id,
                           email=f"demo{i}@example.test", role=identity.role,
                           password_hash="unused", active=True))

    def override():
        with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override
    model = FakeModel()
    monkeypatch.setattr(drafts, "get_model", lambda: model)
    with TestClient(app) as client:
        def headers(identity):
            return {"Authorization": "Bearer " + issue_token(identity)}
        response = client.post("/tickets", headers=headers(agent),
                               json={"title": "Timeout", "description": "API timeout"})
        assert response.status_code == 201
        path = "/tickets/" + response.json()["id"] + "/drafts"
        yield client, headers(agent), headers(admin), headers(outsider), path, model, factory
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.mark.parametrize("decision", ["approved", "rejected"])
def test_generate_and_review_persisted(workspace, decision):
    client, agent, admin, _, path, model, factory = workspace
    response = client.post(path, headers=agent)
    assert response.status_code == 201
    draft = response.json()
    assert model.calls == 2
    assert draft["status"] == "pending_review"
    assert draft["reviewed_by"] is None
    assert client.get(path, headers=admin).json() == [draft]
    decision_path = f"{path}/{draft['id']}/decision"
    response = client.patch(decision_path, headers=admin, json={"status": decision})
    assert response.status_code == 200
    assert response.json()["status"] == decision
    assert response.json()["reviewed_at"]
    assert response.json()["reviewed_by"]
    assert client.patch(decision_path, headers=admin, json={"status": decision}).status_code == 409
    with factory() as db:
        row = db.get(ResponseDraft, draft["id"])
        assert row.status == decision
        assert row.reviewed_by == response.json()["reviewed_by"]


def test_permissions_and_tenant_isolation(workspace):
    client, agent, admin, outsider, path, model, _ = workspace
    assert client.post(path).status_code == 401
    assert client.get(path, headers=outsider).status_code == 404
    assert client.post(path, headers=outsider).status_code == 404
    assert model.calls == 0
    draft = client.post(path, headers=agent).json()
    decision_path = f"{path}/{draft['id']}/decision"
    assert client.patch(decision_path, headers=agent, json={"status": "approved"}).status_code == 403
    assert client.patch(decision_path, headers=outsider, json={"status": "approved"}).status_code == 404
    assert client.patch(decision_path, headers=admin, json={"status": "pending_review"}).status_code == 422
    assert client.patch(decision_path, headers=admin, json={"status": "approved", "reviewed_by": str(uuid4())}).status_code == 422
    assert client.get(path, headers=agent).json()[0]["status"] == "pending_review"


def test_failed_generation_does_not_persist(workspace, monkeypatch):
    client, agent, _, _, path, _, factory = workspace

    def fail(*args):
        raise ValueError("Malformed provider response")

    monkeypatch.setattr(drafts, "run_support", fail)
    response = client.post(path, headers=agent)
    assert response.status_code == 502
    assert response.json()["detail"] == "AI draft generation failed"
    with factory() as db:
        assert db.scalars(select(ResponseDraft)).all() == []


def test_no_provider_configured(workspace, monkeypatch):
    client, agent, _, _, path, _, _ = workspace
    monkeypatch.setattr(drafts, "get_model", original_get_model)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert client.post(path, headers=agent).status_code == 503


def test_github_context_is_tenant_scoped(workspace, monkeypatch):
    client, agent, _, outsider, path, _, _ = workspace
    monkeypatch.setattr(drafts, "github_config", lambda tenant: ({"demo/repo"}, "fake-token"))
    def run(model, db, identity, title, description, reader, repository, paths):
        assert reader.allowed == {identity.tenant_id: {"demo/repo"}}
        assert repository == "demo/repo"
        assert paths == ["api.py"]
        return {"reply": "Check latency.", "sources": []}
    monkeypatch.setattr(drafts, "run_support", run)
    payload = {"repository": "demo/repo", "paths": ["api.py"]}
    assert client.post(path, headers=outsider, json=payload).status_code == 404
    assert client.post(path, headers=agent, json={**payload, "repository": "other/repo"}).status_code == 404
    assert client.post(path, headers=agent, json={**payload, "token": "forbidden"}).status_code == 422
    response = client.post(path, headers=agent, json=payload)
    assert response.status_code == 201
    assert response.json()["status"] == "pending_review"


def test_github_missing_config(workspace, monkeypatch):
    client, agent, _, _, path, _, factory = workspace
    monkeypatch.setenv("GITHUB_TENANT_CONFIG", "{}")
    assert client.post(path, headers=agent, json={
        "repository": "demo/repo", "paths": ["api.py"]
    }).status_code == 503
    with factory() as db:
        assert db.scalars(select(ResponseDraft)).all() == []
