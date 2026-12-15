import base64

import httpx
import pytest

from github_client import GitHubReader


def reader(content, calls):
    def handle(request):
        calls.append(request)
        return httpx.Response(200, json={
            "type": "file", "encoding": "base64",
            "content": base64.b64encode(content.encode()).decode(),
        })
    return GitHubReader(httpx.Client(transport=httpx.MockTransport(handle)),
                        {1: {"demo/service"}})


def test_read_only():
    calls = []
    result = reader("print(1)", calls).read(1, "demo/service", "src/main.py")
    assert result["content"] == "print(1)"
    assert calls[0].method == "GET"
    assert calls[0].url.host == "api.github.com"


def test_other_tenant_denied_before_request():
    calls = []
    with pytest.raises(PermissionError):
        reader("print(1)", calls).read(2, "demo/service", "main.py")
    assert not calls


@pytest.mark.parametrize("path", ["../main.py", ".env", "settings.py", "a%2fb.py"])
def test_sensitive_paths_denied(path):
    calls = []
    with pytest.raises(ValueError):
        reader("print(1)", calls).read(1, "demo/service", path)
    assert not calls


@pytest.mark.parametrize("content", ['password = "fake-value"', "x" * 8001])
def test_unsafe_content_denied(content):
    with pytest.raises(ValueError):
        reader(content, []).read(1, "demo/service", "main.py")
