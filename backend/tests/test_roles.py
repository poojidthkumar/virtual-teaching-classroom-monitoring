"""Role-based access control tests (M1-P04, M1-P05)."""
import pytest

from tests.conftest import auth_header

PROTECTED = {
    "teacher": "/api/teacher/profile",
    "student": "/api/student/profile",
    "admin": "/api/admin/profile",
}

# Expected status for (logged-in role, route group).
ACCESS_MATRIX = [
    (user, area, 200 if user == area else 403)
    for user in ("teacher", "student", "admin")
    for area in ("teacher", "student", "admin")
]


@pytest.mark.parametrize("user_role,area,expected", ACCESS_MATRIX, ids=[f"{u}->{a}" for u, a, _ in ACCESS_MATRIX])
def test_role_access_matrix(client, tokens, user_role, area, expected):
    response = client.get(PROTECTED[area], headers=auth_header(tokens[user_role]))
    assert response.status_code == expected
    if expected == 200:
        assert response.json()["role"] == user_role
    else:
        assert response.json()["detail"] == "You do not have permission to access this resource"


@pytest.mark.parametrize("area", list(PROTECTED))
def test_protected_routes_need_a_token(client, area):
    response = client.get(PROTECTED[area])
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_student_cannot_use_teacher_course_api(client, tokens):
    response = client.get("/api/teacher/courses", headers=auth_header(tokens["student"]))
    assert response.status_code == 403


def test_admin_cannot_use_teacher_course_api(client, tokens):
    response = client.post(
        "/api/teacher/courses",
        json={"course_name": "Admin Course"},
        headers=auth_header(tokens["admin"]),
    )
    assert response.status_code == 403
