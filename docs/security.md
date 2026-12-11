# Security implementation

The authentication primitives use Argon2 password hashing and HS256 JWTs with a 30-minute lifetime, issuer and audience checks, and required identity claims. Configure JWT_SECRET using a randomly generated secret of at least 32 bytes; never commit it.

## Identity persistence

Migration 0002 adds tenants and users, with globally unique normalized email addresses, a tenant foreign key and an admin/agent role constraint. Run `alembic upgrade head` from backend, then `python provision.py` to create a synthetic tenant and its initial administrator. The password is entered interactively and stored only as an Argon2 hash. This command is intended for trusted local operators.

## Ticket ownership

Migration 0003 adds a nullable tenant foreign key and index. Existing unassigned tickets remain quarantined (invisible to every tenant); no ownership is guessed. New tickets always inherit the authenticated user's tenant. All ticket routes require a valid active identity; reads and updates are scoped by tenant, including administrators. Cross-tenant IDs return 404. Both roles may manage their own tenant's tickets. Legacy assignment requires a separately reviewed operator procedure.

Login rate limiting, database-level row security and runtime verification remain pending. Do not expose the demo publicly.

## Browser session

Sign in using a locally provisioned account. The React dashboard keeps the access token in memory only, attaches it to ticket requests and clears the session on sign-out or an HTTP 401 response. Reloading the page requires signing in again. Expiration is detected on the next API request; logout does not revoke a previously issued token on the server. No refresh token is implemented. Use HTTPS for any future deployment. Run `npm test` and `npm run build` in frontend to validate the client.
