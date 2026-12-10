from uuid import UUID, uuid4
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import TicketRow, get_db

from auth_routes import router as auth_router

app = FastAPI(title="AI Support Hub")
app.include_router(auth_router)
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
def create_ticket(data: TicketInput, db: Session = Depends(get_db)):
    ticket = TicketRow(id=str(uuid4()), status="open", **data.model_dump())
    db.add(ticket)
    db.commit()
    return ticket

@app.get("/tickets", response_model=list[Ticket])
def list_tickets(db: Session = Depends(get_db)):
    return list(db.scalars(select(TicketRow).order_by(TicketRow.id)))

@app.get("/tickets/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: UUID, db: Session = Depends(get_db)):
    ticket = db.get(TicketRow, str(ticket_id))
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    return ticket

@app.patch("/tickets/{ticket_id}", response_model=Ticket)
def update_ticket(ticket_id: UUID, data: StatusUpdate, db: Session = Depends(get_db)):
    ticket = get_ticket(ticket_id, db)
    ticket.status = data.status
    db.commit()
    return ticket
