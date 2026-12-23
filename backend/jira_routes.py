import json
import os
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from database import JiraImport, TicketRow, get_db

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
    return read_issue(key, tenant_config(identity.tenant_id))


def read_issue(key, config):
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


@router.post("/issues/{key}/import")
def import_issue(key: str, db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    config = tenant_config(identity.tenant_id)
    issue = read_issue(key, config)
    site = config["url"].rstrip("/")
    query = select(JiraImport).where(JiraImport.tenant_id == identity.tenant_id,
                                     JiraImport.site == site, JiraImport.issue_key == issue["key"])
    existing = db.scalar(query)
    if existing:
        return {"ticket_id": existing.ticket_id, "created": False}
    priority = {"highest": "high", "high": "high", "low": "low", "lowest": "low"}.get(issue["priority"].lower(), "medium")
    ticket = TicketRow(id=str(uuid4()), tenant_id=identity.tenant_id,
                       title=issue["summary"][:200], description=f'Imported Jira issue {issue["key"]}. Original status: {issue["status"]}.',
                       priority=priority, status="open")
    try:
        db.add(ticket)
        db.flush()
        db.add(JiraImport(ticket_id=ticket.id, tenant_id=identity.tenant_id, site=site, issue_key=issue["key"]))
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(query)
        if existing is None:
            raise
        return {"ticket_id": existing.ticket_id, "created": False}
    return {"ticket_id": ticket.id, "created": True}
