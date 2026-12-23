from uuid import uuid4
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from database import Base, TenantRow, TicketRow
from auth import Identity
import jira_routes


def test_import_is_idempotent_and_tenant_scoped(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(jira_routes, "tenant_config", lambda _: {"url": "https://demo.atlassian.net"})
    monkeypatch.setattr(jira_routes, "read_issue", lambda key, config: {"key": key, "summary": "Demo timeout", "status": "Done", "priority": "High"})
    with Session(engine) as db:
        a, b = str(uuid4()), str(uuid4())
        db.add_all([TenantRow(id=a, name="A"), TenantRow(id=b, name="B")])
        db.commit()
        first = Identity(user_id=str(uuid4()), tenant_id=a, role="agent")
        second = Identity(user_id=str(uuid4()), tenant_id=b, role="agent")
        result = jira_routes.import_issue("DEMO-1", db, first)
        assert result["created"] is True
        assert jira_routes.import_issue("DEMO-1", db, first) == {"ticket_id": result["ticket_id"], "created": False}
        other = jira_routes.import_issue("DEMO-1", db, second)
        assert other["ticket_id"] != result["ticket_id"]
        tickets = list(db.scalars(select(TicketRow)))
        assert len(tickets) == 2
        assert all(t.priority == "high" and t.status == "open" for t in tickets)
    engine.dispose()
