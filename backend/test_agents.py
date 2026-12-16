from types import SimpleNamespace
import json
import pytest
from agents import diagnose
from llm import ClaudeModel

class FakeMessages:
    def __init__(self, stop_reason="end_turn"):
        self.stop_reason = stop_reason

    def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(stop_reason=self.stop_reason, content=[
            SimpleNamespace(type="text", text="Check gateway logs.")
        ])

def test_diagnostic_draft():
    messages = FakeMessages()
    model = ClaudeModel(SimpleNamespace(messages=messages), "test-model")
    assert diagnose(model, "Timeout", "Synthetic API failure") == "Check gateway logs."
    assert json.loads(messages.request["messages"][0]["content"])["title"] == "Timeout"
    assert "human review" in messages.request["system"]

def test_incomplete_response():
    model = ClaudeModel(SimpleNamespace(messages=FakeMessages("max_tokens")), "test-model")
    with pytest.raises(ValueError, match="Incomplete"):
        model.generate("system", "prompt")

def test_blank_ticket():
    with pytest.raises(ValueError):
        diagnose(None, "", "description")


from agents import document_answer

class FakeDocumentationModel:
    def __init__(self, response):
        self.response = response

    def generate(self, system, prompt):
        self.payload = json.loads(prompt)
        return json.dumps(self.response)

PASSAGE = {"document_id": "synthetic-doc", "position": 0,
           "title": "Gateway guide", "content": "Check upstream latency."}

def test_documentation_citations():
    model = FakeDocumentationModel({"answer": "Check latency.", "citations": [1, 1]})
    result = document_answer(model, "Timeout?", [PASSAGE])
    assert result["sources"] == [{"source_id": 1, "document_id": "synthetic-doc",
                                  "position": 0, "title": "Gateway guide"}]
    assert model.payload["passages"][0]["content"] == PASSAGE["content"]

@pytest.mark.parametrize("citation", [0, 2, True, "1"])
def test_documentation_rejects_unknown_citations(citation):
    model = FakeDocumentationModel({"answer": "Draft", "citations": [citation]})
    with pytest.raises(ValueError, match="Unknown source"):
        document_answer(model, "Timeout?", [PASSAGE])

def test_documentation_without_evidence():
    assert document_answer(None, "Timeout?", [])["sources"] == []


def test_knowledge_agent_uses_authenticated_tenant(monkeypatch):
    from agents import answer_from_knowledge
    import knowledge

    db = object()
    def retrieve(session, tenant_id, query, limit):
        assert (session, tenant_id, query, limit) == (db, "tenant-a", "Timeout?", 5)
        return [PASSAGE]
    monkeypatch.setattr(knowledge, "retrieve_passages", retrieve)
    model = FakeDocumentationModel({"answer": "Check latency.", "citations": [1]})
    result = answer_from_knowledge(model, db, SimpleNamespace(tenant_id="tenant-a"), "Timeout?")
    assert result["sources"][0]["document_id"] == "synthetic-doc"


from agents import analyze_code

def test_code_analysis_citations():
    model = FakeDocumentationModel({"analysis": "Check the timeout.", "citations": [1, 1]})
    result = analyze_code(model, "Why timeout?", [{"path": "api.py", "content": "timeout = 1"}])
    assert result == {"analysis": "Check the timeout.", "sources": [{"source_id": 1, "path": "api.py"}]}

@pytest.mark.parametrize("citation", [0, 2, True, "1"])
def test_code_analysis_rejects_unknown_citations(citation):
    model = FakeDocumentationModel({"analysis": "Draft", "citations": [citation]})
    with pytest.raises(ValueError, match="Unknown code citation"):
        analyze_code(model, "Why timeout?", [{"path": "api.py", "content": "timeout = 1"}])

def test_code_analysis_without_evidence():
    assert analyze_code(None, "Why timeout?", [])["sources"] == []

def test_code_analysis_bounds_context():
    model = FakeDocumentationModel({"analysis": "Insufficient evidence.", "citations": []})
    analyze_code(model, "Why timeout?", [{"path": f"{i}.py", "content": "x" * 9000} for i in range(6)])
    assert len(model.payload["excerpts"]) == 5
    assert len(model.payload["excerpts"][0]["content"]) == 8000


def test_github_agent_uses_authenticated_tenant():
    from agents import analyze_from_github
    from github_client import GitHubReader
    import base64
    import httpx

    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/repos/demo/service/contents/api.py"
        return httpx.Response(200, json={"type": "file", "encoding": "base64",
            "content": base64.b64encode(b"timeout = 1").decode()})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        reader = GitHubReader(client, {"tenant-a": {"demo/service"}})
        model = FakeDocumentationModel({"analysis": "Check timeout.", "citations": [1]})
        result = analyze_from_github(model, reader, SimpleNamespace(tenant_id="tenant-a"),
                                     "Timeout?", "demo/service", ["api.py", "api.py"])
        assert result["sources"] == [{"source_id": 1, "path": "demo/service/api.py"}]
        assert len(model.payload["excerpts"]) == 1
        with pytest.raises(PermissionError):
            analyze_from_github(None, reader, SimpleNamespace(tenant_id="tenant-b"),
                                "Timeout?", "demo/service", ["api.py"])


def test_github_agent_rejects_excess_paths_before_reading():
    from agents import analyze_from_github
    with pytest.raises(ValueError, match="five"):
        analyze_from_github(None, None, None, "Timeout?", "demo/service", ["api.py"] * 6)


def test_github_agent_empty_paths_without_model():
    from agents import analyze_from_github
    assert analyze_from_github(None, None, None, "Timeout?", "demo/service", [])["sources"] == []


from agents import draft_response

def test_response_draft_requires_review():
    model = FakeDocumentationModel({"reply": "Please check latency.", "citations": [1, 1, 2]})
    result = draft_response(model, "Timeout", "Synthetic failure", "Possible latency",
        {"answer": "Check latency", "sources": [{"document_id": "demo"}]},
        {"analysis": "Check timeout", "sources": [{"path": "api.py"}]})
    assert result["status"] == "pending_review"
    assert result["reply"] == "Please check latency."
    assert [s["kind"] for s in result["sources"]] == ["documentation", "code"]
    assert all("finding" not in s for s in result["sources"])

@pytest.mark.parametrize("citation", [0, 2, True, "1"])
def test_response_rejects_unknown_citations(citation):
    model = FakeDocumentationModel({"reply": "Draft", "citations": [citation]})
    with pytest.raises(ValueError, match="Unknown response citation"):
        draft_response(model, "Timeout", "Synthetic failure", "Possible latency",
            {"answer": "Check latency", "sources": [{"document_id": "demo"}]},
            {"analysis": "No code", "sources": []})

def test_response_without_sources():
    model = FakeDocumentationModel({"reply": "Please provide timestamps.", "citations": []})
    result = draft_response(model, "Timeout", "Synthetic failure", "Missing evidence",
        {"answer": "No documentation", "sources": []},
        {"analysis": "No code", "sources": []})
    assert result["sources"] == []
    assert result["status"] == "pending_review"
