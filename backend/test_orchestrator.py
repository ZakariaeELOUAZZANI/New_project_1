from types import SimpleNamespace

import pytest

import orchestrator


def test_graph_returns_review_draft(monkeypatch):
    calls = []
    identity = SimpleNamespace(tenant_id=42)

    def diagnostic(*args):
        calls.append("diagnostic")
        return "Possible timeout"

    def documentation(model, db, user, question):
        assert user is identity
        calls.append("documentation")
        return {"answer": "Check latency", "sources": []}

    def code(model, reader, user, question, repository, paths):
        assert user is identity
        assert paths == ["api.py"]
        calls.append("code")
        return {"analysis": "Check timeout", "sources": []}

    def response(model, title, description, diagnostic, documentation, code_analysis):
        assert diagnostic == "Possible timeout"
        assert documentation["answer"] == "Check latency"
        assert code_analysis["analysis"] == "Check timeout"
        calls.append("response")
        return {"reply": "Please provide timestamps.", "status": "pending_review", "sources": []}

    for name, fn in (("diagnose", diagnostic), ("answer_from_knowledge", documentation),
                     ("analyze_from_github", code), ("draft_response", response)):
        monkeypatch.setattr(orchestrator, name, fn)
    result = orchestrator.run_support(None, None, identity, "Timeout", "API timeout",
                                      object(), "demo/repo", ["api.py"])
    assert calls == ["diagnostic", "documentation", "code", "response"]
    assert result["status"] == "pending_review"


def test_retrieval_failure_stops_graph(monkeypatch):
    monkeypatch.setattr(orchestrator, "diagnose", lambda *args: "diagnostic")

    def fail(*args):
        raise PermissionError("Denied")

    monkeypatch.setattr(orchestrator, "answer_from_knowledge", fail)
    monkeypatch.setattr(orchestrator, "draft_response", lambda *args: pytest.fail("Unexpected draft"))
    with pytest.raises(PermissionError):
        orchestrator.run_support(None, None, object(), "Timeout", "API timeout")


def test_paths_require_reader():
    with pytest.raises(ValueError):
        orchestrator.run_support(None, None, object(), "Timeout", "API timeout",
                                 paths=["api.py"])
