from getpass import getpass
from uuid import uuid4
from sqlalchemy import select
from auth import hash_password
from database import Session, TenantRow, UserRow

def provision(name: str, email: str, password: str):
    name, email = name.strip(), email.strip().lower()
    if not name or len(name) > 200 or not email or len(email) > 254 or "@" not in email:
        raise ValueError("Invalid tenant name or email")
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters")
    with Session.begin() as db:
        if db.scalar(select(UserRow).where(UserRow.email == email)):
            raise ValueError("Email already registered")
        tenant = TenantRow(id=str(uuid4()), name=name)
        db.add(tenant)
        db.flush()
        db.add(UserRow(id=str(uuid4()), tenant_id=tenant.id, email=email,
                       password_hash=hash_password(password), role="admin", active=True))
        return tenant.id

if __name__ == "__main__":
    name = input("Tenant name: ")
    email = input("Admin email: ")
    password = getpass("Password: ")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match")
    print("Created tenant:", provision(name, email, password))
