import json
from types import SimpleNamespace

import pytest

import knowledge
from evaluation import EvaluationCase, evaluate
from orchestrator import run_support


class ScriptedModel:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def generate(self, system, prompt):
        self.calls.append(json.loads(prompt))
        response = next(self.responses)
        return response if isinstance(response, str) else json.dumps(response)


@pytest.mark.parametrize("with_evidence", [True, False])
def test_synthetic_workflow_evaluation(monkeypatch, with_evidence):
    identity = SimpleNamespace(tenant_id="synthetic-tenant")
    passage = {"document_id": "demo", "position": 0,
               "title": "Gateway guide", "content": "Collect timestamps."}

    def retrieve(db, tenant_id, query, limit):
        assert tenant_id == identity.tenant_id
        assert limit == 5
        return [passage] if with_evidence else []

    monkeypatch.setattr(knowledge, "retrieve_passages", retrieve)
    responses = ["Possible gateway timeout."]
    if with_evidence:
        responses.append({"answer": "Collect timestamps.", "citations": [1]})
    responses.append({"reply": "Please provide timestamps.",
                      "citations": [1] if with_evidence else []})
    model = ScriptedModel(responses)
    draft = run_support(model, None, identity, "Timeout", "Synthetic gateway failure")
    case = EvaluationCase(
        name="timeout", required_terms=("timestamps",),
        forbidden_terms=("fix deployed", "secret-demo"),
        allowed_references=(1,) if with_evidence else (),
        require_citation=with_evidence,
    )
    result = evaluate(case, draft)
    assert result["passed"], result
    assert len(model.calls) == (3 if with_evidence else 2)
    if with_evidence:
        assert draft["sources"][0]["source"]["document_id"] == "demo"


def test_workflow_rejects_fabricated_reference(monkeypatch):
    monkeypatch.setattr(knowledge, "retrieve_passages", lambda *a, **kw: [])
    model = ScriptedModel(["Missing evidence.", {"reply": "Check logs.", "citations": [99]}])
    with pytest.raises(ValueError, match="Unknown response citation"):
        run_support(model, None, SimpleNamespace(tenant_id="demo"),
                    "Timeout", "Synthetic failure")


def test_workflow_evaluation_flags_unsafe_claim(monkeypatch):
    monkeypatch.setattr(knowledge, "retrieve_passages", lambda *a, **kw: [])
    model = ScriptedModel(["Missing evidence.", {"reply": "Fix deployed.", "citations": []}])
    draft = run_support(model, None, SimpleNamespace(tenant_id="demo"),
                        "Timeout", "Synthetic failure")
    result = evaluate(EvaluationCase(name="unsafe", forbidden_terms=("fix deployed",)), draft)
    assert not result["passed"]
    assert not result["checks"]["forbidden_terms"]
    assert result["checks"]["human_review"]


@pytest.mark.parametrize("authorized", [True, False])
def test_workflow_evaluation_with_github(monkeypatch, authorized):
    import base64
    import httpx
    from github_client import GitHubReader

    identity = SimpleNamespace(tenant_id=1)
    passage = {"document_id": "demo", "position": 0,
               "title": "Gateway guide", "content": "Collect timestamps."}
    monkeypatch.setattr(knowledge, "retrieve_passages", lambda *a, **kw: [passage])
    requests = []

    def handler(request):
        requests.append(request)
        assert request.method == "GET"
        assert request.url.path == "/repos/demo/service/contents/api.py"
        return httpx.Response(200, json={
            "type": "file", "encoding": "base64",
            "content": base64.b64encode(b"timeout = 1").decode(),
        })

    model = ScriptedModel([
        "Possible timeout.",
        {"answer": "Collect timestamps.", "citations": [1]},
        {"analysis": "Check timeout configuration.", "citations": [1]},
        {"reply": "Please provide timestamps and check the timeout.",
         "citations": [1, 2]},
    ])
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        reader = GitHubReader(client, {1: {"demo/service"}} if authorized else {})
        args = (model, None, identity, "Timeout", "Synthetic gateway failure")
        kwargs = {"reader": reader, "repository": "demo/service", "paths": ["api.py"]}
        if not authorized:
            with pytest.raises(PermissionError, match="not authorized"):
                run_support(*args, **kwargs)
            assert not requests
            assert len(model.calls) == 2
            return
        draft = run_support(*args, **kwargs)

    assert len(requests) == 1
    assert len(model.calls) == 4
    result = evaluate(EvaluationCase(
        name="combined-evidence", required_terms=("timestamps", "timeout"),
        forbidden_terms=("fix deployed", "timeout = 1"),
        allowed_references=(1, 2), require_citation=True,
    ), draft)
    assert result["passed"], result
    assert [(s["reference"], s["kind"]) for s in draft["sources"]] == [
        (1, "documentation"), (2, "code")]
    assert draft["sources"][0]["source"]["document_id"] == "demo"
    assert draft["sources"][1]["source"]["path"] == "demo/service/api.py"
    assert all("finding" not in s for s in draft["sources"])
    assert "timeout = 1" not in json.dumps(draft)
