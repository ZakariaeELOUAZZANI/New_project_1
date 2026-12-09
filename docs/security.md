# Security implementation

The authentication primitives use Argon2 password hashing and HS256 JWTs with a 30-minute lifetime, issuer and audience checks, and required identity claims. Configure JWT_SECRET using a randomly generated secret of at least 32 bytes; never commit it.

## Identity persistence

Migration 0002 adds tenants and users, with globally unique normalized email addresses, a tenant foreign key and an admin/agent role constraint. Run `alembic upgrade head` from backend, then `python provision.py` to create a synthetic tenant and its initial administrator. The password is entered interactively and stored only as an Argon2 hash. This command is intended for trusted local operators.

The ticket API is still unauthenticated. Login, token-to-user validation, ticket ownership migration, tenant-scoped queries and dashboard integration are pending. Do not expose the API publicly. Migration execution has not yet been verified.
