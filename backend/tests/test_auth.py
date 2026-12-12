from fastapi import HTTPException
import pytest
from app.auth import create_token, current_user, hash_password, require_admin, verify_password
from fastapi.security import HTTPAuthorizationCredentials


def test_password_hashing_and_verification():
    hashed = hash_password("Secret@123")
    assert hashed != "Secret@123"
    assert verify_password("Secret@123", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_jwt_token_and_role_checks():
    student_token = create_token("user123", "student")
    claims = current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=student_token))
    assert claims["sub"] == "user123"
    assert claims["role"] == "student"

    with pytest.raises(HTTPException) as exc:
        require_admin(claims)
    assert exc.value.status_code == 403

    admin_token = create_token("admin123", "admin")
    admin_claims = current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=admin_token))
    assert require_admin(admin_claims)["role"] == "admin"


def test_invalid_token_rejected():
    with pytest.raises(HTTPException) as exc:
        current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad.token.value"))
    assert exc.value.status_code == 401
