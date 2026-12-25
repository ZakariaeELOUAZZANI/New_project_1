import os
from functools import lru_cache
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from auth import Identity
from auth_routes import current_user, require_admin
from database import KnowledgeDocument, KnowledgeChunk, get_db
from chunking import split_document
from embeddings import embed, similarity, SemanticEmbedder
from pgvector.sqlalchemy import Vector
from sqlalchemy import cast
from embeddings import DIMENSIONS

LEXICAL_MODEL = "hashed-token-v1"

@lru_cache(maxsize=1)
def semantic_encoder():
    return SemanticEmbedder()

def active_encoder():
    model = os.getenv("EMBEDDING_MODEL", LEXICAL_MODEL)
    if model == LEXICAL_MODEL:
        return model, embed
    if model == SemanticEmbedder.model_id:
        try:
            return model, semantic_encoder().embed
        except Exception as exc:
            raise HTTPException(503, "Semantic encoder unavailable") from exc
    raise HTTPException(503, "Unsupported embedding model")

router = APIRouter(prefix="/knowledge")

class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=100000)

@router.post("/documents", status_code=201)
def ingest(data: DocumentInput, db: Session = Depends(get_db), identity: Identity = Depends(require_admin)):
    chunks = split_document(data.content)
    if not chunks or not data.title.strip():
        raise HTTPException(422, "Document must not be blank")
    model, encode = active_encoder()
    vectors = []
    for chunk in chunks:
        try:
            vectors.append(encode(chunk))
        except ValueError:
            vectors.append(None)
    document = KnowledgeDocument(id=str(uuid4()), tenant_id=identity.tenant_id, title=data.title.strip(), content=data.content.strip())
    db.add(document)
    db.flush()
    db.add_all([KnowledgeChunk(id=str(uuid4()), document_id=document.id, position=i, content=chunk, embedding=vectors[i], embedding_model=model if vectors[i] is not None else None) for i, chunk in enumerate(chunks)])
    db.commit()
    return {"id": document.id, "title": document.title, "chunk_count": len(chunks)}

@router.get("/documents")
def documents(db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    rows = db.execute(select(KnowledgeDocument.id, KnowledgeDocument.title).where(KnowledgeDocument.tenant_id == identity.tenant_id).order_by(KnowledgeDocument.id)).all()
    return [{"id": row.id, "title": row.title} for row in rows]

class SearchInput(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=20)

@router.post("/search")
def search(data: SearchInput, db: Session = Depends(get_db), identity: Identity = Depends(current_user)):
    return retrieve_passages(db, identity.tenant_id, data.query, data.limit)


def retrieve_passages(db: Session, tenant_id: str, query: str, limit: int = 5):
    if not 1 <= limit <= 20:
        raise ValueError("Invalid retrieval limit")
    model, encode = active_encoder()
    try:
        vector = encode(query)
    except ValueError:
        raise HTTPException(422, "Query must contain searchable text")
    statement = select(KnowledgeChunk, KnowledgeDocument.title).join(KnowledgeDocument).where(
        KnowledgeDocument.tenant_id == tenant_id,
        KnowledgeChunk.embedding.is_not(None), KnowledgeChunk.embedding_model == model)
    if db.get_bind().dialect.name == "postgresql":
        distance = cast(KnowledgeChunk.embedding, Vector(DIMENSIONS)).cosine_distance(vector)
        rows = db.execute(statement.add_columns(distance).order_by(distance, KnowledgeChunk.id).limit(limit)).all()
        ranked = [(chunk, title, 1 - float(dist)) for chunk, title, dist in rows]
    else:
        ranked = [(chunk, title, similarity(chunk.embedding, vector)) for chunk, title in db.execute(statement) if chunk.embedding is not None]
        ranked.sort(key=lambda row: (-row[2], row[0].id))
        ranked = ranked[:limit]
    return [{"document_id": chunk.document_id, "title": title, "position": chunk.position,
             "content": chunk.content, "score": score} for chunk, title, score in ranked if score > 0]

@router.post("/reindex")
def reindex(db: Session = Depends(get_db), identity: Identity = Depends(require_admin)):
    model, encode = active_encoder()
    statement = select(KnowledgeChunk).join(KnowledgeDocument).where(
        KnowledgeDocument.tenant_id == identity.tenant_id)
    count = 0
    for chunk in db.scalars(statement):
        if chunk.embedding is not None and chunk.embedding_model == model:
            continue
        try:
            chunk.embedding = encode(chunk.content)
            chunk.embedding_model = model
            count += 1
        except ValueError:
            continue
    db.commit()
    return {"indexed": count}
