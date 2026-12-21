# Human review workflow

Run `alembic upgrade head` from backend before starting the API.

1. Authenticate via POST /auth/login and use the returned Bearer token.
2. Create or select a ticket in your tenant.
3. POST /tickets/{ticket_id}/drafts without a body. The server uses the saved ticket and authenticated tenant. The provider must be configured; do not use real customer data in this demo.
4. GET /tickets/{ticket_id}/drafts lists drafts for that ticket.
5. An administrator of the same tenant can PATCH /tickets/{ticket_id}/drafts/{draft_id}/decision with {"status":"approved"} or {"status":"rejected"}.

Generated drafts always start pending_review and retain source references, creator and creation time. Decisions are one-way and record the authenticated reviewer and UTC timestamp. A conditional SQL update prevents a concurrent or repeated decision from silently overwriting the first one (409 Conflict). Cross-tenant ticket or draft references return 404; unauthorized review attempts return 403. No request can set the initial review status, reviewer or tenant. There is no message delivery or external write API. Approval indicates an internal human review, not that a customer received a response.

The current MVP permits multiple drafts per ticket and requires an administrator for decisions (agents can generate and list). Ticket descriptions over 2000 characters are rejected for draft generation. A missing provider configuration returns 503; recognized provider errors and malformed model responses return a generic 502. Model outputs and citations still require factual review; secret detection is not a guarantee. A rate limiter, provider cost limits, optional GitHub paths, real provider integration tests are pending.

## Dashboard

Sign in, select Review drafts on a ticket, and generate or refresh drafts. Administrators can approve or reject pending drafts; agents can only generate and read them. The server remains the authority for permissions. Approval is internal and never sends a message. Provider configuration is required for generation.
