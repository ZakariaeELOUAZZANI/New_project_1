from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from auth import Identity
from auth_routes import current_user, require_admin
from database import KnowledgeDocument, KnowledgeChunk, get_db
from chunking import split_document

router = APIRouter(prefix="/knowledge")

class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=100000)

@router.post("/documents", status_code=201)
def ingest(data: DocumentInput, db: Session = Depends(get_db), identity: Identity = Depends(require_admin)):
    chunks = split_document(data.content)
    if not chunks or not data.title.strip():
        raise HTTPException(422, "Document must not be blank")
    document = KnowledgeDocument(id=str(uuid4()), tenant_id=identity.tenant_id, title=data.title.strip(), content=data.content.strip())
    db.add(document)
    db.flush()
    db.add_all([KnowledgeChunk(id=str(uuid4()), document_id=document.id, position=i, content=chunk) for i, chunk in enumerate(chunks)])
    db.commit()
    return {"id": document.id, "title": document.title, "chunk_count": len(chunks)}

@router.get("/documents")
def documents(db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    rows = db.execute(select(KnowledgeDocument.id, KnowledgeDocument.title).where(KnowledgeDocument.tenant_id == identity.tenant_id).order_by(KnowledgeDocument.id)).all()
    return [{"id": row.id, "title": row.title} for row in rows]
