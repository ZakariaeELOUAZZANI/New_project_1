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
