# AI Support Hub

B2B technical support portfolio application with human-approved AI response drafts.

## Local backend

From `backend`, install dependencies with `pip install -r requirements.txt`, run `alembic upgrade head`, then `uvicorn main:app --reload`. Run `pytest` for tests. API documentation: http://localhost:8000/docs.

SQLite is the default local database. Tests use isolated temporary SQLite files.

## PostgreSQL with Docker

Copy .env.example to .env and choose a local alphanumeric password. Run `docker compose up --build` from the repository root. The API applies migrations at startup. PostgreSQL data is stored in a named volume. The API binds to localhost only.

## Local dashboard

With the backend running on port 8000, open another terminal in `frontend`, run `npm install` and `npm run dev`, then visit http://127.0.0.1:5173. The Vite proxy forwards API requests to FastAPI. The dashboard supports ticket creation, status changes, search and priority/status filters. Run `npm test` and `npm run build` to validate the frontend. This is a local development interface, not a production deployment.

## Status

Ticket persistence is implemented. Authentication, tenant isolation, vector retrieval and AI integrations are planned, not implemented. Use synthetic data only. Do not expose this unauthenticated API publicly.

## Security development

Password hashing and JWT primitives are implemented but not connected to the API yet. See [security notes](docs/security.md). The ticket API remains unauthenticated.

Tenant and user persistence is now implemented in migration 0002. For local administrator provisioning, run `python provision.py` after migrations. See the security notes for limitations; ticket routes are not protected yet.

## Login API

Set JWT_SECRET to a randomly generated secret of at least 32 bytes in the API process environment. After provisioning a user, POST /auth/login with email and password as JSON. Use the returned access_token in the Authorization: Bearer header for GET /auth/me. Disabled users and changed roles or tenant memberships invalidate existing tokens. The administrator dependency is available but ticket routes remain unprotected pending tenant migration. Do not expose this development API publicly. Login rate limiting and frontend authentication are pending.
