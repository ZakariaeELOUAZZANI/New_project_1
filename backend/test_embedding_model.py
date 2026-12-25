from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from database import Base, TenantRow, KnowledgeDocument, KnowledgeChunk
from embeddings import embed
from knowledge import retrieve_passages, LEXICAL_MODEL


def test_retrieval_excludes_other_models():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(TenantRow(id="tenant", name="Demo"))
        db.add(KnowledgeDocument(id="doc", tenant_id="tenant", title="Demo", content="timeout"))
        for i, model in enumerate([LEXICAL_MODEL, "semantic", None]):
            db.add(KnowledgeChunk(id=str(i), document_id="doc", position=i, content="timeout", embedding=embed("timeout"), embedding_model=model))
        db.commit()
        results = retrieve_passages(db, "tenant", "timeout")
        assert [row["position"] for row in results] == [0]
