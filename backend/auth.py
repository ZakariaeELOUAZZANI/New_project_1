import os
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from pwdlib import PasswordHash
from pydantic import BaseModel

passwords = PasswordHash.recommended()
Role = Literal["admin", "agent"]
ISSUER = "ai-support-hub"
AUDIENCE = "support-api"

class Identity(BaseModel):
    user_id: str
    tenant_id: str
    role: Role

def signing_key():
    key = os.environ.get("JWT_SECRET", "")
    if len(key.encode()) < 32:
        raise RuntimeError("JWT_SECRET must contain at least 32 bytes")
    return key

def hash_password(password: str) -> str:
    return passwords.hash(password)

def verify_password(password: str, encoded: str) -> bool:
    return passwords.verify(password, encoded)

def issue_token(identity: Identity) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({
        "sub": identity.user_id, "tenant": identity.tenant_id,
        "role": identity.role, "iat": now, "exp": now + timedelta(minutes=30),
        "iss": ISSUER, "aud": AUDIENCE,
    }, signing_key(), algorithm="HS256")

def decode_token(token: str) -> Identity:
    claims = jwt.decode(token, signing_key(), algorithms=["HS256"],
        issuer=ISSUER, audience=AUDIENCE,
        options={"require": ["sub", "tenant", "role", "iat", "exp", "iss", "aud"]})
    return Identity(user_id=claims["sub"], tenant_id=claims["tenant"], role=claims["role"])
