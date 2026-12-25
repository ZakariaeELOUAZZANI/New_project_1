import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from types import SimpleNamespace
from database import Base, TenantRow, KnowledgeDocument, KnowledgeChunk
from embeddings import embed, SemanticEmbedder
import knowledge

def test_semantic_reindex_is_tenant_scoped(monkeypatch):
    monkeypatch.setenv("EMBEDDING_MODEL", SemanticEmbedder.model_id)
    monkeypatch.setattr(knowledge, "semantic_encoder", lambda: SimpleNamespace(embed=embed))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for tenant in ("a", "b"):
            db.add(TenantRow(id=tenant, name=tenant))
            db.add(KnowledgeDocument(id=tenant, tenant_id=tenant, title="Demo", content="timeout"))
            db.add(KnowledgeChunk(id=tenant, document_id=tenant, position=0, content="timeout", embedding=embed("timeout"), embedding_model=knowledge.LEXICAL_MODEL))
        db.commit()
        assert knowledge.retrieve_passages(db, "a", "timeout") == []
        assert knowledge.reindex(db, SimpleNamespace(tenant_id="a")) == {"indexed": 1}
        assert knowledge.reindex(db, SimpleNamespace(tenant_id="a")) == {"indexed": 0}
        assert len(knowledge.retrieve_passages(db, "a", "timeout")) == 1
        assert knowledge.retrieve_passages(db, "b", "timeout") == []
        assert db.get(KnowledgeChunk, "b").embedding_model == knowledge.LEXICAL_MODEL

def test_unknown_model_fails_closed(monkeypatch):
    monkeypatch.setenv("EMBEDDING_MODEL", "unknown")
    with pytest.raises(HTTPException) as error:
        knowledge.active_encoder()
    assert error.value.status_code == 503
