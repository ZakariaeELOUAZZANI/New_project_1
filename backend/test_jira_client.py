import httpx
import pytest

from jira_client import JiraReader


def test_read_issue():
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/rest/api/3/issue/DEMO-1"
        assert request.url.params["fields"] == "summary,status,priority"
        return httpx.Response(200, json={"key": "DEMO-1", "fields": {
            "summary": "Synthetic timeout", "status": {"name": "Open"},
            "priority": None, "description": "Not requested"}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        reader = JiraReader(client, "https://demo.atlassian.net", {"DEMO"})
        assert reader.read_issue("DEMO-1") == {
            "key": "DEMO-1", "summary": "Synthetic timeout",
            "status": "Open", "priority": "Unspecified"}


@pytest.mark.parametrize("key,error", [
    ("OTHER-1", PermissionError), ("../DEMO-1", ValueError)])
def test_reject_before_network(key, error):
    def handler(request):
        pytest.fail("Unexpected network request")
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(error):
            JiraReader(client, "https://demo.atlassian.net", {"DEMO"}).read_issue(key)


@pytest.mark.parametrize("url", ["http://demo.atlassian.net",
    "https://demo.atlassian.net.evil.test", "https://demo.atlassian.net:443",
    "https://demo.atlassian.net/path"])
def test_invalid_url(url):
    with httpx.Client() as client:
        with pytest.raises(ValueError):
            JiraReader(client, url, {"DEMO"})


@pytest.mark.parametrize("status", [302, 401, 429])
def test_upstream_error(status):
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(status, headers={"Location": "https://evil.test"})
    )) as client:
        with pytest.raises(httpx.HTTPStatusError):
            JiraReader(client, "https://demo.atlassian.net", {"DEMO"}).read_issue("DEMO-1")


def test_oversized_response():
    with httpx.Client(transport=httpx.MockTransport(
        lambda request: httpx.Response(200, content=b"x" * 65537)
    )) as client:
        with pytest.raises(ValueError):
            JiraReader(client, "https://demo.atlassian.net", {"DEMO"}).read_issue("DEMO-1")
