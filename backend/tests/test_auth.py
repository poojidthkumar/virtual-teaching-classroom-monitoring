"""Registration and login tests (M1-P03, M1-P04)."""
from datetime import timedelta

import jwt
import pytest

from app.core.security import create_access_token, decode_access_token
from tests.conftest import PASSWORD, auth_header, deactivate, login, register


class TestRegister:
    def test_register_teacher_returns_201_without_password(self, client):
        response = register(client, "Test Teacher", "Teacher@Test.com", "teacher")
        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "teacher@test.com"  # stored in lower case
        assert body["role"] == "teacher"
        assert body["is_active"] is True
        assert "password" not in body and "password_hash" not in body

    def test_register_student(self, client):
        assert register(client, "Test Student", "student@test.com", "student").status_code == 201

    def test_duplicate_email_returns_409(self, client):
        register(client, "Test Teacher", "teacher@test.com", "teacher")
        response = register(client, "Copy", "TEACHER@test.com", "teacher")
        assert response.status_code == 409
        assert response.json()["detail"] == "A user with this email is already registered"

    @pytest.mark.parametrize(
        "payload_change",
        [
            {"role": "admin"},          # admins cannot self-register
            {"password": "short"},      # below 8 characters
            {"password": "x" * 80},     # above the 72-byte bcrypt limit
            {"email": "not-an-email"},
            {"name": "A"},
        ],
        ids=["admin-role", "short-password", "long-password", "bad-email", "short-name"],
    )
    def test_invalid_registration_returns_422(self, client, payload_change):
        payload = {"name": "Valid Name", "email": "valid@test.com", "password": PASSWORD, "role": "teacher"}
        payload.update(payload_change)
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 422
        assert isinstance(response.json()["detail"], list)


class TestLogin:
    def test_login_success_returns_token_and_user(self, client):
        register(client, "Test Teacher", "teacher@test.com", "teacher")
        response = login(client, "Teacher@Test.com")
        assert response.status_code == 200
        body = response.json()
        assert body["token_type"] == "bearer"
        assert body["expires_in"] > 0
        assert body["user"]["role"] == "teacher"
        claims = decode_access_token(body["access_token"])
        assert claims["sub"] == str(body["user"]["id"])
        assert claims["role"] == "teacher"

    def test_wrong_password_returns_401(self, client):
        register(client, "Test Teacher", "teacher@test.com", "teacher")
        response = login(client, "teacher@test.com", "wrong-password")
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"

    def test_unknown_email_gives_same_401_message(self, client):
        response = login(client, "nobody@test.com")
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"

    def test_disabled_account_returns_403(self, client):
        register(client, "Test Student", "student@test.com", "student")
        deactivate("student@test.com")
        response = login(client, "student@test.com")
        assert response.status_code == 403
        assert response.json()["detail"] == "This account is disabled"


class TestCurrentUser:
    def test_me_with_valid_token(self, client, tokens):
        response = client.get("/api/auth/me", headers=auth_header(tokens["teacher"]))
        assert response.status_code == 200
        assert response.json()["email"] == "teacher@test.com"

    def test_me_without_token_returns_401(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 401
        assert response.json()["detail"] == "Not authenticated"

    def test_me_with_malformed_token_returns_401(self, client):
        response = client.get("/api/auth/me", headers=auth_header("not.a.token"))
        assert response.status_code == 401

    def test_me_with_expired_token_returns_401(self, client, tokens):
        expired = create_access_token(1, "teacher", expires_delta=timedelta(seconds=-5))
        response = client.get("/api/auth/me", headers=auth_header(expired))
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid or expired token"

    def test_token_signed_with_other_key_returns_401(self, client, tokens):
        forged = jwt.encode({"sub": "1", "role": "admin", "exp": 9_999_999_999}, "another-secret-key-value-1234567890", algorithm="HS256")
        assert client.get("/api/auth/me", headers=auth_header(forged)).status_code == 401

    def test_token_of_disabled_user_is_rejected(self, client, tokens):
        deactivate("student@test.com")
        response = client.get("/api/auth/me", headers=auth_header(tokens["student"]))
        assert response.status_code == 401
