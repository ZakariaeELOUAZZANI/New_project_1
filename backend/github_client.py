import base64
import binascii
import re
from urllib.parse import quote

import httpx

_REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
_SAFE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".java", ".go", ".rs", ".cs"}
_SECRET = re.compile(
    r"(?i)(?:api[_-]?key|password|secret|token|authorization)\s*[:=]\s*['\"]?[^\s'\"]+"
    r"|(?:gh[pousr]_|github_pat_|sk-ant-|AKIA)[A-Za-z0-9_-]+"
    r"|-----BEGIN [^-]+PRIVATE KEY-----"
)


class GitHubReader:
    def __init__(self, client: httpx.Client, allowed_repositories: dict[int, set[str]]):
        self.client = client
        self.allowed = {tenant: {repo.lower() for repo in repos}
                        for tenant, repos in allowed_repositories.items()}

    def read(self, tenant_id: int, repository: str, path: str) -> dict:
        if not _REPO.fullmatch(repository) or repository.lower() not in self.allowed.get(tenant_id, set()):
            raise PermissionError("Repository is not authorized")
        parts = path.split("/")
        if any(not p or p.startswith(".") or not re.fullmatch(r"[A-Za-z0-9_.-]+", p) for p in parts):
            raise ValueError("Invalid source path")
        if "." + parts[-1].rsplit(".", 1)[-1].lower() not in _SAFE_SUFFIXES:
            raise ValueError("Unsupported source type")
        if any(re.search(r"(?i)secret|credential|password|token|config|settings", p) for p in parts):
            raise ValueError("Sensitive source path")
        url = "https://api.github.com/repos/" + repository + "/contents/" + quote(path, safe="/")
        with self.client.stream("GET", url, headers={"Accept": "application/vnd.github+json"},
                                follow_redirects=False, timeout=10) as response:
            response.raise_for_status()
            payload = bytearray()
            for chunk in response.iter_bytes():
                payload.extend(chunk)
                if len(payload) > 40000:
                    raise ValueError("Source response too large")
        import json
        data = json.loads(payload)
        if not isinstance(data, dict) or data.get("type") != "file" or data.get("encoding") != "base64":
            raise ValueError("Expected a regular source file")
        try:
            raw = base64.b64decode("".join(data["content"].split()), validate=True)
            content = raw.decode("utf-8")
        except (KeyError, TypeError, ValueError, binascii.Error) as exc:
            raise ValueError("Invalid source content") from exc
        if len(raw) > 8000 or "\x00" in content:
            raise ValueError("Unsupported source content")
        if _SECRET.search(content):
            raise ValueError("Potential secret in source")
        return {"path": repository + "/" + path, "content": content}
