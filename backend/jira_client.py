import re
from urllib.parse import urlsplit

import httpx


class JiraReader:
    def __init__(self, client: httpx.Client, base_url: str, projects: set[str]):
        url = urlsplit(base_url)
        if (url.scheme != "https" or not url.hostname
                or not re.fullmatch(r"[a-z0-9-]+\.atlassian\.net", url.hostname)
                or url.netloc != url.hostname or url.path not in ("", "/")
                or url.query or url.fragment):
            raise ValueError("Invalid Jira Cloud URL")
        self.client = client
        self.base_url = base_url.rstrip("/")
        self.projects = projects

    def read_issue(self, key: str) -> dict:
        if not re.fullmatch(r"[A-Z][A-Z0-9]{0,19}-[1-9][0-9]{0,9}", key):
            raise ValueError("Invalid issue key")
        if key.split("-")[0] not in self.projects:
            raise PermissionError("Project is not authorized")
        with self.client.stream(
            "GET", f"{self.base_url}/rest/api/3/issue/{key}",
            params={"fields": "summary,status,priority"},
            headers={"Accept": "application/json"},
            timeout=10, follow_redirects=False,
        ) as response:
            response.raise_for_status()
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > 65536:
                    raise ValueError("Jira response too large")
        import json
        data = json.loads(body)
        try:
            fields = data["fields"]
            if data["key"] != key:
                raise ValueError("Unexpected issue key")
            summary = fields["summary"]
            status = fields["status"]["name"]
            priority = (fields.get("priority") or {}).get("name", "Unspecified")
            if not all(isinstance(v, str) and 0 < len(v) <= 500
                       for v in (summary, status, priority)):
                raise ValueError("Invalid issue fields")
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid Jira response") from exc
        return {"key": key, "summary": summary, "status": status, "priority": priority}
