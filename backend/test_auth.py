import jwt
import pytest
from auth import Identity, issue_token, decode_token, hash_password, verify_password

@pytest.fixture(autouse=True)
def secret(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "synthetic-test-key-not-for-production-123")

def test_password():
    encoded = hash_password("demo-password")
    assert encoded != "demo-password"
    assert verify_password("demo-password", encoded)
    assert not verify_password("wrong", encoded)

def test_token_roundtrip():
    identity = Identity(user_id="demo", tenant_id="tenant-a", role="agent")
    assert decode_token(issue_token(identity)) == identity

def test_wrong_key(monkeypatch):
    token = issue_token(Identity(user_id="demo", tenant_id="tenant-a", role="agent"))
    monkeypatch.setenv("JWT_SECRET", "another-synthetic-test-key-not-for-production")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token)

def test_missing_secret(monkeypatch):
    monkeypatch.delenv("JWT_SECRET")
    with pytest.raises(RuntimeError):
        issue_token(Identity(user_id="demo", tenant_id="tenant-a", role="agent"))
