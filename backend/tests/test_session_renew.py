"""Stay signed in (M2-P07)."""
import time
from datetime import timedelta

from app.core.security import create_access_token, decode_access_token
from tests.conftest import auth_header


def test_renew_gives_a_new_token_of_the_same_login(client, tokens):
    old = decode_access_token(tokens["student"])
    r = client.post("/api/auth/renew", headers=auth_header(tokens["student"]))
    assert r.status_code == 200 and r.json()["user"]["role"] == "student" and r.json()["expires_in"] == 3600
    new = decode_access_token(r.json()["access_token"])
    assert new["sub"] == old["sub"] and new["since"] == old["since"] and new["exp"] >= old["exp"]
    assert client.get("/api/auth/me", headers=auth_header(r.json()["access_token"])).status_code == 200


def test_renew_needs_a_valid_and_recent_login(client, tokens):
    assert client.post("/api/auth/renew").status_code == 401
    user = int(decode_access_token(tokens["student"])["sub"])
    assert client.post("/api/auth/renew", headers=auth_header(create_access_token(user, "student", timedelta(seconds=-5)))).status_code == 401
    long_ago = create_access_token(user, "student", since=int(time.time()) - 13 * 3600)
    assert client.post("/api/auth/renew", headers=auth_header(long_ago)).status_code == 403
