"""Wrong data never breaks the server, and CORS works on every kind of answer (M2-P09)."""
import re

import pytest

from app.main import app
from tests.conftest import auth_header
from tests.test_errors import FRONTEND

TOO_LARGE = str(10**30)
WRONG_IDS = ("0", "-1", TOO_LARGE, "abc", "%00")
# These start work outside the server or are tested with their own limits
SKIP = ("/api/auth/login", "/system-status/check")


def operations(method: str | None = None):
    for path, item in app.openapi()["paths"].items():
        for name in item:
            if (method is None or name == method) and not any(s in path for s in SKIP):
                yield name.upper(), path


def check(response, what):
    assert response.status_code < 500 or response.status_code == 503, f"{what}: {response.status_code}"
    if response.status_code >= 400:
        assert set(response.json()) == {"detail", "request_id"}, what


@pytest.mark.parametrize("role", ["teacher", "student", "admin"])
def test_wrong_ids_give_a_clear_error(client, tokens, role):
    for method, path in operations():
        if "{" in path:
            for wrong in WRONG_IDS:
                url = re.sub(r"\{[^}]+\}", wrong, path)
                check(client.request(method, url, headers=auth_header(tokens[role])), f"{method} {url}")


@pytest.mark.parametrize("role", ["teacher", "student", "admin"])
def test_wrong_bodies_give_a_clear_error(client, tokens, role):
    headers = {**auth_header(tokens[role]), "Content-Type": "application/json"}
    for method in ("post", "put", "patch"):
        for name, path in operations(method):
            url = re.sub(r"\{[^}]+\}", "1", path)
            for body in (b"{", b"[]", b"null", b'"a"', b"\xff\xfe", b"{}"):
                check(client.request(name, url, headers=headers, content=body), f"{name} {url} {body!r}")


def test_values_the_database_cannot_hold(client, tokens):
    h = {**auth_header(tokens["teacher"]), "Content-Type": "application/json"}
    for path, body in (("/api/teacher/courses", rb'{"course_name": "Half \ud83d emoji"}'), ("/api/sessions", b'{"course_id": 1%s}' % (b"0" * 30))):
        r = client.post(path, headers=h, content=body)
        assert r.status_code == 422 and "request_id" in r.json(), path
    r = client.post("/api/teacher/courses", headers=h, content='{"course_name": "OS 😀 இயக்க முறைமை"}'.encode())
    assert r.status_code == 201 and r.json()["course_name"].startswith("OS 😀")


def test_cors_headers_are_on_every_answer(client, tokens):
    h = {**auth_header(tokens["student"]), "Origin": FRONTEND}
    for expected, method, path, more in ((200, "GET", "/health", {}), (401, "GET", "/api/auth/me", {"headers": {"Origin": FRONTEND}}),
                                         (403, "GET", "/api/admin/users", {}), (404, "GET", "/api/student/lessons/99", {}),
                                         (422, "POST", "/api/doubt/ask", {"json": {}}), (500, "GET", "/debug/error", {})):
        r = client.request(method, path, **{"headers": h, **more})
        assert r.status_code == expected
        assert r.headers["access-control-allow-origin"] == FRONTEND and "X-Request-ID" in r.headers["access-control-expose-headers"], path


def test_cors_is_closed_for_other_websites(client):
    for origin in ("https://example.com", "null", FRONTEND + ".example.com"):
        r = client.options("/api/teacher/courses", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})
        assert r.status_code == 400 and "access-control-allow-origin" not in r.headers
        assert "access-control-allow-origin" not in client.get("/health", headers={"Origin": origin}).headers


def test_cors_allows_every_method_and_header_of_the_screens(client):
    for method in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        r = client.options("/api/teacher/courses", headers={"Origin": FRONTEND, "Access-Control-Request-Method": method,
                                                           "Access-Control-Request-Headers": "authorization,content-type"})
        assert r.status_code == 200, method
