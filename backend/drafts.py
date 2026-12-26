import json
import os

import httpx
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from anthropic import APIError
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from auth import Identity
from auth_routes import current_user, require_admin
from database import ResponseDraft, TicketRow, get_db
from github_client import GitHubReader
from llm import ClaudeModel
from orchestrator import run_support

router = APIRouter(prefix="/tickets/{ticket_id}/drafts", tags=["drafts"])


class DraftView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    ticket_id: UUID
    reply: str
    sources: list[dict]
    status: Literal["pending_review", "approved", "rejected"]
    created_at: datetime
    created_by: UUID
    reviewed_by: UUID | None
    reviewed_at: datetime | None

    @field_validator("created_at", "reviewed_at")
    @classmethod
    def normalize_utc(cls, value):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["approved", "rejected"]


class CodeContext(BaseModel):
    model_config = ConfigDict(extra="forbid")
    repository: str = Field(min_length=3, max_length=200)
    paths: list[str] = Field(min_length=1, max_length=5)


def github_config(tenant_id):
    try:
        config = json.loads(os.getenv("GITHUB_TENANT_CONFIG", "{}")).get(str(tenant_id))
        if not isinstance(config, dict):
            raise ValueError()
        repositories, token = config["repositories"], config["token"]
        if not isinstance(repositories, list) or not repositories or not all(
            isinstance(repo, str) and repo for repo in repositories
        ) or not isinstance(token, str) or not token.strip():
            raise ValueError()
        return set(repositories), token
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise HTTPException(503, "GitHub is not configured for this tenant") from exc


def owned_ticket(db, identity, ticket_id):
    ticket = db.scalar(select(TicketRow).where(
        TicketRow.id == str(ticket_id), TicketRow.tenant_id == identity.tenant_id))
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket


def draft_query(identity, ticket_id):
    return select(ResponseDraft).where(
        ResponseDraft.tenant_id == identity.tenant_id,
        ResponseDraft.ticket_id == str(ticket_id))


def get_model():
    if not os.getenv("ANTHROPIC_API_KEY") or not os.getenv("ANTHROPIC_MODEL"):
        raise HTTPException(503, "AI provider is not configured")
    return ClaudeModel()


@router.post("", response_model=DraftView, status_code=201)
def generate_draft(ticket_id: UUID, context: CodeContext | None = None, db: Session = Depends(get_db),
                   identity: Identity = Depends(current_user)):
    ticket = owned_ticket(db, identity, ticket_id)
    if not ticket.title.strip() or not ticket.description.strip() or len(ticket.description) > 2000:
        raise HTTPException(422, "Draft generation requires a title and 1 to 2000 description characters")
    model = get_model()
    try:
        if context is None:
            result = run_support(model, db, identity, ticket.title, ticket.description)
        else:
            repositories, token = github_config(identity.tenant_id)
            if context.repository.lower() not in {repo.lower() for repo in repositories}:
                raise HTTPException(404, "Repository not found")
            with httpx.Client(headers={"Authorization": "Bearer " + token}, trust_env=False) as client:
                reader = GitHubReader(client, {identity.tenant_id: repositories})
                result = run_support(model, db, identity, ticket.title, ticket.description,
                                     reader, context.repository, context.paths)
    except PermissionError as error:
        raise HTTPException(404, "Repository not found") from error
    except (ValueError, APIError, httpx.HTTPError) as error:
        raise HTTPException(502, "AI draft generation failed") from error
    draft = ResponseDraft(
        id=str(uuid4()), tenant_id=identity.tenant_id, ticket_id=ticket.id,
        created_by=identity.user_id, reply=result["reply"], sources=result["sources"],
        status="pending_review", created_at=datetime.now(timezone.utc),
    )
    db.add(draft)
    db.commit()
    return draft


@router.get("", response_model=list[DraftView])
def list_drafts(ticket_id: UUID, db: Session = Depends(get_db),
                identity: Identity = Depends(current_user)):
    owned_ticket(db, identity, ticket_id)
    return list(db.scalars(draft_query(identity, ticket_id).order_by(
        ResponseDraft.created_at.desc(), ResponseDraft.id)))


@router.patch("/{draft_id}/decision", response_model=DraftView)
def review_draft(ticket_id: UUID, draft_id: UUID, data: Decision,
                 db: Session = Depends(get_db), identity: Identity = Depends(require_admin)):
    owned_ticket(db, identity, ticket_id)
    query = draft_query(identity, ticket_id).where(ResponseDraft.id == str(draft_id))
    draft = db.scalar(query)
    if draft is None:
        raise HTTPException(404, "Draft not found")
    result = db.execute(update(ResponseDraft).where(
        ResponseDraft.id == str(draft_id),
        ResponseDraft.ticket_id == str(ticket_id),
        ResponseDraft.tenant_id == identity.tenant_id,
        ResponseDraft.status == "pending_review",
    ).values(
        status=data.status, reviewed_by=identity.user_id,
        reviewed_at=datetime.now(timezone.utc),
    ))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Draft has already been reviewed")
    db.commit()
    db.refresh(draft)
    return draft
