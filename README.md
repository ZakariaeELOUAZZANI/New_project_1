# AI Support Hub

B2B technical support portfolio application with human-approved AI response drafts.

## Local backend

From `backend`, install dependencies with `pip install -r requirements.txt`, run `alembic upgrade head`, then `uvicorn main:app --reload`. Run `pytest` for tests. API documentation: http://localhost:8000/docs.

SQLite is the default local database. Tests use isolated temporary SQLite files.

## PostgreSQL with Docker

Copy .env.example to .env and choose a local alphanumeric password and a random JWT_SECRET of at least 32 bytes. Run `docker compose up --build` from the repository root. The API applies migrations at startup. PostgreSQL data is stored in a named volume. The API binds to localhost only.

## Local dashboard

With the backend running on port 8000, open another terminal in `frontend`, run `npm install` and `npm run dev`, then visit http://127.0.0.1:5173. The Vite proxy forwards API requests to FastAPI. The dashboard supports ticket creation, status changes, search and priority/status filters. Run `npm test` and `npm run build` to validate the frontend. This is a local development interface, not a production deployment.

## Status

Ticket persistence is implemented. Backend authentication and tenant-scoped ticket access are implemented. Local vector retrieval, LangGraph orchestration and persistent draft review endpoints are implemented. The dashboard supports draft generation and human review; external integrations are still in development. Use synthetic data only. Do not expose this development API publicly.

## Security development

Password hashing and JWT primitives are connected to the login API. See [security notes](docs/security.md).

Tenant and user persistence is now implemented in migration 0002. For local administrator provisioning, run `python provision.py` after migrations. See the security notes for limitations; ticket routes require authentication.

## Login API

Set JWT_SECRET to a randomly generated secret of at least 32 bytes in the API process environment. After provisioning a user, POST /auth/login with email and password as JSON. Use the returned access_token in the Authorization: Bearer header for GET /auth/me. Disabled users and changed roles or tenant memberships invalidate existing tokens. The administrator dependency is available and ticket routes enforce tenant ownership. Do not expose this development API publicly. Login rate limiting is pending.

## Tenant-scoped tickets

Run `alembic upgrade head` before starting the API. All ticket requests now require the Bearer token from login. Existing unassigned tickets are hidden, not deleted. The dashboard now signs in before accessing protected tickets. See [security notes](docs/security.md).

## Browser session

Sign in using a locally provisioned account. The React dashboard keeps the access token in memory only, attaches it to ticket requests and clears the session on sign-out or an HTTP 401 response. Reloading the page requires signing in again. Expiration is detected on the next API request; logout does not revoke a previously issued token on the server. No refresh token is implemented. Use HTTPS for any future deployment. Run `npm test` and `npm run build` in frontend to validate the client.

## Knowledge base

Migration 0004 enables the vector extension on PostgreSQL and creates tenant-owned documents and ordered chunks. SQLite supports document ingestion and local similarity search. Administrators can POST /knowledge/documents with title and content (plain text, up to 100000 characters). Authenticated users can GET /knowledge/documents to list their own tenant's document metadata. Documents are split into 1000-character chunks with 150-character overlap. Local lexical embeddings and similarity search support AI draft generation. PostgreSQL must have pgvector installed and the migration user must be allowed to enable the extension. Use synthetic documents only.

## Vector retrieval

Migration 0005 adds 384-dimensional embeddings. New imports are indexed automatically. Administrators can POST /knowledge/reindex to index existing chunks. Authenticated users can POST /knowledge/search with {"query":"API timeout","limit":5} to retrieve positive-scoring chunks from their own tenant, including document IDs, titles and positions. PostgreSQL uses pgvector cosine distance; SQLite uses a local dot product on normalized vectors. The deterministic hashed-token embedding is a lexical demo baseline, not a semantic model. It requires no API key and sends no text externally. Reindex all documents when changing embedding models. See [retrieval notes](docs/retrieval.md).

Missing embeddings are stored as SQL NULL on SQLite. Retrieval skips legacy JSON null values and reindexing retries missing vectors only; changing embedding models requires a separate full rebuild.

## Diagnostic agent

The Claude adapter and internal diagnostic draft function are implemented but not exposed through an API. Configure ANTHROPIC_API_KEY and ANTHROPIC_MODEL locally; use synthetic tickets only. See [agent notes](docs/agents.md). Tests use a fake provider. The diagnostic is now used by the LangGraph workflow and draft generation API.

## Documentation agent

`document_answer` accepts up to five retrieved passages and returns an internal JSON-derived draft with validated source IDs, document IDs, titles and chunk positions. Duplicate citations are removed; unknown IDs and malformed responses are rejected. Empty retrieval returns a fixed response without calling Claude. The caller must supply tenant-scoped passages from the retrieval layer; the agent itself does not query the database or enforce tenant ownership. Citation validation checks references, not factual entailment. Semantic embeddings and end-to-end live provider validation remain pending.


## Retrieval integration

`answer_from_knowledge` retrieves up to five passages using the authenticated identity’s tenant ID and passes them to the documentation agent. The search endpoint shares the same retrieval function. This internal service is not yet exposed as an agent API; callers must supply a server-authenticated identity. Semantic embeddings and end-to-end isolation tests remain pending.


## Code analysis agent

An internal code analysis function accepts bounded, authorized code excerpts and returns a draft with validated source references. It does not execute code or write to GitHub. Read-only repository retrieval is implemented internally; the draft endpoint accepts authorized repository selection. See [agent notes](docs/agents.md).

## Read-only GitHub source retrieval

`GitHubReader` uses GET requests to the GitHub contents API with a server-supplied tenant repository allowlist. It rejects unsupported or sensitive paths, oversized responses and common secret patterns. Use only synthetic source files and a dedicated read-only credential configured outside the repository. Secret detection is heuristic, not a guarantee; review source before sending it to a model. The internal `analyze_from_github` service connects the reader to the code agent using a server-authenticated identity. The draft endpoint exposes optional authorized code retrieval. Tests use HTTPX mock transport; no live GitHub request is required.

The service accepts at most five paths, deduplicates them and aborts before model invocation if any read fails. Repository permissions must be supplied by trusted server configuration; persistent allowlists and live integration tests remain pending.


## Response drafting agent

`draft_response` combines the ticket, diagnostic and cited findings into a customer-facing draft with validated references and a fixed pending_review status. It has no delivery mechanism. Persistent approval, orchestration and draft API wiring are implemented below. See [agent notes](docs/agents.md).

## LangGraph orchestration

`run_support` in `backend/orchestrator.py` executes diagnostic, tenant-scoped documentation retrieval, optional authorized GitHub analysis, and response drafting sequentially. The graph returns an internal pending_review draft only. It stops on errors and does not send messages or mutate external systems. Callers must provide a server-authenticated identity and a trusted repository reader. Persistent approvals and draft API wiring are implemented; live integration validation remains pending. Run `pytest test_orchestrator.py` from backend after installing requirements.

## Persistent draft review

Migration 0006 creates tenant-owned response drafts. Authenticated agents and administrators can generate an internal draft using POST /tickets/{ticket_id}/drafts and list drafts using GET on the same path. Generation uses the stored ticket, tenant-scoped knowledge retrieval and the LangGraph workflow; optional authorized GitHub code retrieval is supported. Configure ANTHROPIC_API_KEY and ANTHROPIC_MODEL in the server environment to enable generation. Only administrators in the owning tenant can approve or reject a pending draft using PATCH /tickets/{ticket_id}/drafts/{draft_id}/decision with a JSON status of approved or rejected. The decision records the reviewer and timestamp and cannot be overwritten. Approval never sends a message. The frontend review screen is implemented. Production rate limits and live provider tests remain pending. See [review workflow](docs/review.md).

## Jira Cloud

A read-only internal Jira REST v3 adapter is implemented with project allowlisting and bounded responses. Tenant configuration and ticket import API are implemented. See [Jira integration](docs/jira.md).


## Authenticated issue preview

Set JIRA_TENANT_CONFIG in the server environment to a JSON object keyed by tenant ID. Each entry contains url, email, token and projects (an array of allowed project keys). Use a dedicated read-only credential and never commit the configuration. Docker Compose passes this variable to the API. Authenticated users can GET /jira/issues/{key} to preview summary, status and priority from their own configured Jira instance. No browser-supplied host or credentials are accepted. Missing configuration returns 503; disallowed projects return 404. Import persistence, duplicate prevention and UI are implemented; live tests remain pending.


## Persistent Jira import

Run `alembic upgrade head` to apply migration 0007. Authenticated users can POST /jira/issues/{key}/import to create a local ticket from an authorized Jira issue. The response contains ticket_id and created. Repeated imports of the same tenant, site and issue key return the existing ticket without overwriting local changes. Imported tickets start open; Jira priority is mapped to local priority and the original status is recorded in the description. Jira remains read-only. Dashboard integration is implemented; live verification is pending.

## Dashboard import

Sign in, enter a synthetic issue key such as SUP-123, preview its summary, status and priority, then select Import ticket. The dashboard refreshes local tickets, clears filters and opens the imported ticket's draft review. Repeated imports reuse the existing ticket. No Jira credentials are entered in the browser and no Jira issue is modified. Run `npm test` and `npm run build` in frontend. Live Jira and browser verification remain pending.


## Semantic retrieval preparation

A local 384-dimensional semantic encoder adapter is implemented with optional dependencies and offline model loading. It is not yet connected to ingestion or search: model identity and safe reindexing must be implemented first. See [retrieval notes](docs/retrieval.md).

## Embedding model identity

Run `alembic upgrade head` to apply migration 0008. Retrieval now filters by embedding model identity. The active model remains lexical; semantic activation and full rebuild are pending.

## Opt-in semantic retrieval

For local development, install the optional encoder dependency and cache the model as described in the retrieval notes. Set EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 in the API process, restart, and call POST /knowledge/reindex as an administrator for each tenant. Schedule downtime during this switch: old vectors are excluded until rebuilt. The default remains hashed-token-v1. To roll back, unset the variable, restart and reindex each tenant again. The rebuild is synchronous and intended for small demo datasets; large deployments need bounded jobs. No automatic fallback mixes vector models. Real model quality and PostgreSQL integration remain to be verified.

## Optional GitHub evidence in draft generation

Set GITHUB_TENANT_CONFIG in the server environment to a JSON object keyed by tenant ID, with each entry containing repositories (an array of owner/repo strings) and token (a dedicated read-only credential). Never commit real configuration. Docker Compose passes the variable to the API. POST /tickets/{ticket_id}/drafts optionally accepts {"repository":"demo/repo","paths":["api.py"]}; existing bodyless requests still work. Only the authenticated tenant's allowlist is used. Missing configuration returns 503, disallowed repositories return 404, and retrieval failures abort generation. Drafts remain pending human review and no external writes occur. Use synthetic code only; secret screening is heuristic. The draft review panel accepts an optional owner/repository and one to five file paths (one per line). Leave both fields empty to generate without GitHub evidence. The server still enforces tenant authorization; no credentials are entered in the browser. Live integration and browser verification remain pending.

## Observability

Opt-in local OpenTelemetry workflow and agent tracing is available. See [observability notes](docs/observability.md) for configuration, privacy boundaries and remaining work.

HTTP request tracing records method, status and matched route template without raw URLs, headers or bodies. HTTP request counts and latency histograms are available, with opt-in OTLP HTTP export for traces and metrics. Live collector validation remains pending.

## Draft evaluation

Run the offline regression checks with `cd backend && pytest -q test_evaluation.py`. See [evaluation limitations](docs/evaluation.md).

Run `cd backend && pytest -q test_workflow_evaluation.py` for synthetic LangGraph evaluation with a scripted model and stub retrieval.

The workflow evaluation also covers combined documentation and GitHub evidence, including tenant denial, using a mocked HTTP transport and the real read-only reader.
