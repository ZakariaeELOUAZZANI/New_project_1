import json
import os

import httpx
from fastapi import APIRouter, Depends, HTTPException

from auth import Identity
from auth_routes import current_user
from jira_client import JiraReader

router = APIRouter(prefix="/jira", tags=["jira"])


def tenant_config(tenant_id):
    try:
        configs = json.loads(os.getenv("JIRA_TENANT_CONFIG", "{}"))
        config = configs.get(tenant_id)
        if config is None:
            raise HTTPException(503, "Jira is not configured for this tenant")
        if not isinstance(config["projects"], list) or not all(
            isinstance(p, str) for p in config["projects"]
        ):
            raise ValueError("Invalid projects")
        if not all(isinstance(config[k], str) and config[k] for k in ("url", "email", "token")):
            raise ValueError("Invalid credentials")
        return config
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(503, "Invalid Jira configuration") from exc


@router.get("/issues/{key}")
def preview_issue(key: str, identity: Identity = Depends(current_user)):
    config = tenant_config(identity.tenant_id)
    with httpx.Client(auth=(config["email"], config["token"]), trust_env=False) as client:
        try:
            reader = JiraReader(client, config["url"], set(config["projects"]))
        except ValueError as exc:
            raise HTTPException(503, "Invalid Jira configuration") from exc
        try:
            return reader.read_issue(key)
        except PermissionError as exc:
            raise HTTPException(404, "Issue not found") from exc
        except (ValueError, httpx.HTTPError) as exc:
            raise HTTPException(502, "Jira issue retrieval failed") from exc
