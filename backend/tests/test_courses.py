"""Course CRUD tests (M1-P06)."""
from tests.conftest import auth_header

URL = "/api/teacher/courses"


def create(client, token, name="Operating Systems", **extra):
    return client.post(URL, json={"course_name": name, **extra}, headers=auth_header(token))


def test_create_course_without_syllabus_is_pending(client, tokens):
    response = create(client, tokens["teacher"], description="Semester 5")
    assert response.status_code == 201
    body = response.json()
    assert body["syllabus_status"] == "pending"
    assert body["has_syllabus"] is False
    assert "syllabus_text" not in body


def test_create_course_with_syllabus_is_uploaded(client, tokens):
    response = create(client, tokens["teacher"], syllabus_text="Unit 1: Processes")
    assert response.status_code == 201
    assert response.json()["syllabus_status"] == "uploaded"


def test_duplicate_name_for_same_teacher_returns_409(client, tokens):
    create(client, tokens["teacher"])
    assert create(client, tokens["teacher"], name="  Operating Systems ").status_code == 409


def test_same_name_for_different_teachers_is_allowed(client, tokens):
    assert create(client, tokens["teacher"]).status_code == 201
    assert create(client, tokens["teacher2"]).status_code == 201


def test_list_returns_only_own_courses(client, tokens):
    create(client, tokens["teacher"], name="Course A")
    create(client, tokens["teacher"], name="Course B")
    create(client, tokens["teacher2"], name="Course C")
    names = {c["course_name"] for c in client.get(URL, headers=auth_header(tokens["teacher"])).json()}
    assert names == {"Course A", "Course B"}


def test_other_teacher_gets_404(client, tokens):
    course_id = create(client, tokens["teacher"]).json()["id"]
    other = auth_header(tokens["teacher2"])
    assert client.get(f"{URL}/{course_id}", headers=other).status_code == 404
    assert client.patch(f"{URL}/{course_id}", json={"description": "x"}, headers=other).status_code == 404
    assert client.delete(f"{URL}/{course_id}", headers=other).status_code == 404


def test_update_syllabus_changes_status(client, tokens):
    headers = auth_header(tokens["teacher"])
    course_id = create(client, tokens["teacher"]).json()["id"]
    response = client.patch(f"{URL}/{course_id}", json={"syllabus_text": "Unit 1: Memory"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["syllabus_status"] == "uploaded"
    status = client.get(f"{URL}/{course_id}/syllabus-status", headers=headers).json()
    assert status == {
        "course_id": course_id,
        "course_name": "Operating Systems",
        "syllabus_status": "uploaded",
        "has_syllabus": True,
        "syllabus_chars": len("Unit 1: Memory"),
    }
    cleared = client.patch(f"{URL}/{course_id}", json={"syllabus_text": ""}, headers=headers)
    assert cleared.json()["syllabus_status"] == "pending"


def test_rename_to_existing_name_returns_409(client, tokens):
    headers = auth_header(tokens["teacher"])
    create(client, tokens["teacher"], name="Course A")
    course_id = create(client, tokens["teacher"], name="Course B").json()["id"]
    assert client.patch(f"{URL}/{course_id}", json={"course_name": "Course A"}, headers=headers).status_code == 409


def test_delete_course(client, tokens):
    headers = auth_header(tokens["teacher"])
    course_id = create(client, tokens["teacher"]).json()["id"]
    assert client.delete(f"{URL}/{course_id}", headers=headers).status_code == 204
    assert client.get(f"{URL}/{course_id}", headers=headers).status_code == 404


def test_blank_course_name_returns_422(client, tokens):
    assert create(client, tokens["teacher"], name="   ").status_code == 422
