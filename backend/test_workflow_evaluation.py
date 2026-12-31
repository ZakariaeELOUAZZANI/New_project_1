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
