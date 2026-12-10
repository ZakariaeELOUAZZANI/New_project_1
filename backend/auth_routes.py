from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from jwt import InvalidTokenError
from auth import Identity, issue_token, decode_token, verify_password, hash_password
from database import UserRow, get_db

router = APIRouter(prefix="/auth")
bearer = HTTPBearer(auto_error=False)
dummy_hash = hash_password("synthetic-unused-password")

class Login(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=1024)

def unauthorized():
    return HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})

@router.post("/login")
def login(data: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(UserRow).where(UserRow.email == data.email.strip().lower()))
    valid = verify_password(data.password, user.password_hash if user else dummy_hash)
    if not valid or not user or not user.active:
        raise unauthorized()
    return {"access_token": issue_token(Identity(user_id=user.id, tenant_id=user.tenant_id, role=user.role)), "token_type": "bearer"}

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    if credentials is None:
        raise unauthorized()
    try:
        identity = decode_token(credentials.credentials)
    except (InvalidTokenError, ValidationError):
        raise unauthorized()
    user = db.get(UserRow, identity.user_id)
    if not user or not user.active or user.tenant_id != identity.tenant_id or user.role != identity.role:
        raise unauthorized()
    return identity

def require_admin(identity: Identity = Depends(current_user)):
    if identity.role != "admin":
        raise HTTPException(403, "Administrator required")
    return identity

@router.get("/me", response_model=Identity)
def me(identity: Identity = Depends(current_user)):
    return identity
