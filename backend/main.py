from uuid import UUID, uuid4
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import TicketRow, get_db

from auth import Identity
from auth_routes import router as auth_router, current_user

from telemetry import configure_tracing, HttpTracingMiddleware

configure_tracing()
app = FastAPI(title="AI Support Hub")
app.add_middleware(HttpTracingMiddleware)
app.include_router(auth_router)
from knowledge import router as knowledge_router
app.include_router(knowledge_router)
from drafts import router as drafts_router
app.include_router(drafts_router)
from jira_routes import router as jira_router
app.include_router(jira_router)
Status = Literal["open", "in_progress", "resolved"]

class TicketInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=5000)
    priority: Literal["low", "medium", "high"] = "medium"

class Ticket(TicketInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    status: Status = "open"

class StatusUpdate(BaseModel):
    status: Status

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/tickets", response_model=Ticket, status_code=201)
def create_ticket(data: TicketInput, db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    ticket = TicketRow(id=str(uuid4()), tenant_id=identity.tenant_id, status="open", **data.model_dump())
    db.add(ticket)
    db.commit()
    return ticket

@app.get("/tickets", response_model=list[Ticket])
def list_tickets(db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    return list(db.scalars(select(TicketRow).where(TicketRow.tenant_id == identity.tenant_id).order_by(TicketRow.id)))

@app.get("/tickets/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: UUID, db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    ticket = db.scalar(select(TicketRow).where(TicketRow.id == str(ticket_id), TicketRow.tenant_id == identity.tenant_id))
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket

@app.patch("/tickets/{ticket_id}", response_model=Ticket)
def update_ticket(ticket_id: UUID, data: StatusUpdate, db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    ticket = get_ticket(ticket_id, db, identity)
    ticket.status = data.status
    db.commit()
    return ticket
