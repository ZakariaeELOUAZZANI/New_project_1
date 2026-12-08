# Security implementation

The authentication primitives use Argon2 password hashing and HS256 JWTs with a 30-minute lifetime, issuer and audience checks, and required identity claims. Configure JWT_SECRET using a randomly generated secret of at least 32 bytes; never commit it.

This is an intermediate implementation. No login endpoint, user database, role enforcement or tenant filtering is wired into the ticket API yet. Do not expose the API publicly. The next step is to implement user provisioning, tenant-scoped queries and authorization tests before enabling authentication in the dashboard.
