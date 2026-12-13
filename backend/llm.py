import os
from typing import Protocol

class TextModel(Protocol):
    def generate(self, system: str, prompt: str) -> str: ...

class ClaudeModel:
    def __init__(self, client=None, model=None):
        self.model = model or os.environ.get("ANTHROPIC_MODEL")
        if not self.model:
            raise ValueError("ANTHROPIC_MODEL is required")
        if client is None:
            from anthropic import Anthropic
            client = Anthropic(timeout=30.0, max_retries=2)
        self.client = client

    def generate(self, system: str, prompt: str) -> str:
        response = self.client.messages.create(
            model=self.model, max_tokens=1024, system=system,
            messages=[{"role": "user", "content": prompt}],
        )
        if response.stop_reason != "end_turn":
            raise ValueError("Incomplete model response")
        text = "\n".join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise ValueError("Empty model response")
        return text
