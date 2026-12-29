"""Lesson video: storage, access and serving in parts (M3-P01)."""
import pytest
from datetime import timedelta
from pathlib import Path

from app.api import videos as videos_api
from app.core import security
from app.core.config import get_settings
from app.services import videos
from tests.conftest import auth_header, deactivate
from tests.test_classroom import course  # noqa: F401  (approved lesson "Loops", draft "Lists", one enrolled student)

MP4 = b"\x00\x00\x00\x18ftypisom" + bytes(range(256)) * 40


def upload(client, course, data=MP4, lesson=0, who="t"):
    return client.put(f"/api/teacher/lessons/{course['lessons'][lesson]}/video",
                      files={"file": ("a.mp4", data, "video/mp4")}, headers=course[who])


def files():
    return sorted(p.name for p in Path(get_settings().video_dir).glob("*"))


@pytest.fixture(autouse=True)
def empty_folder():
    for path in Path(get_settings().video_dir).glob("*"):
        path.unlink()


def test_store_replace_and_delete(client, course):
    url = f"/api/lessons/{course['lessons'][0]}/video"
    assert client.get(url, headers=course["t"]).json()["detail"] == "This lesson has no video yet"
    first = upload(client, course)
    assert first.status_code == 200 and first.json()["size_bytes"] == len(MP4)
    assert upload(client, course, MP4 + b"new").json()["size_bytes"] == len(MP4) + 3
    assert len(files()) == 1                                          # one video for a lesson, no temporary file left
    assert client.get(first.json()["url"]).content == MP4 + b"new"
    gone = client.delete(f"/api/teacher/lessons/{course['lessons'][0]}/video", headers=course["t"])
    assert gone.status_code == 204 and files() == []
    assert client.get(first.json()["url"]).status_code == 404


def test_only_the_teacher_of_an_approved_lesson_can_store(client, course, monkeypatch):
    assert upload(client, course, who="s").status_code == 403
    assert upload(client, course, who="other").status_code == 404
    assert upload(client, course, lesson=1).status_code == 409        # draft
    for wrong in (b"", b"MZ program", MP4.replace(b"isom", b"qt  ", 1), b"<html>not a video</html>"):
        assert upload(client, course, wrong).status_code == 422
    monkeypatch.setattr(videos_api, "MAX_VIDEO_BYTES", 100)
    assert upload(client, course).status_code == 413
    assert files() == []


def test_who_can_watch(client, course, tokens):
    upload(client, course)
    url = f"/api/lessons/{course['lessons'][0]}/video"
    assert client.get(url).status_code == 401
    assert client.get(url, headers=course["other"]).status_code == 404
    assert client.get(url, headers=auth_header(tokens["admin"])).status_code == 404
    address = client.get(url, headers=course["s"]).json()["url"]
    assert client.get(address).content == MP4
    client.delete(f"/api/student/courses/{course['id']}/enroll", headers=course["s"])
    assert client.get(address).status_code == 404                     # left the course: the old address stops too


def test_player_can_jump(client, course):
    address = upload(client, course).json()["url"]
    whole = client.get(address)
    assert whole.headers["content-type"] == "video/mp4" and whole.headers["accept-ranges"] == "bytes"
    part = client.get(address, headers={"Range": "bytes=100-199"})
    assert part.status_code == 206 and part.content == MP4[100:200]
    assert part.headers["content-range"] == f"bytes 100-199/{len(MP4)}"
    assert client.get(address, headers={"Range": f"bytes={len(MP4)}-"}).status_code == 416


def test_ticket_is_for_one_lesson_and_not_a_login(client, course, tokens, monkeypatch):
    address = upload(client, course).json()["url"]
    path, ticket = address.split("?ticket=")
    for wrong in ("", "abc", tokens["teacher"]):
        response = client.get(f"{path}?ticket={wrong}")
        assert response.status_code == 401 and response.json()["request_id"]
    assert client.get(f"/api/lessons/{course['lessons'][1]}/video/file?ticket={ticket}").status_code == 401
    assert client.get("/api/auth/me", headers=auth_header(ticket)).status_code == 401
    monkeypatch.setattr(security, "VIDEO_TICKET_LIFE", timedelta(seconds=-1))
    old = client.get(f"/api/lessons/{course['lessons'][0]}/video", headers=course["t"]).json()["url"]
    assert client.get(old).status_code == 401
    deactivate("teacher@test.com")
    assert client.get(address).status_code == 401


def test_removed_course_removes_its_videos(client, course):
    upload(client, course)
    assert len(files()) == 1
    assert client.delete(f"/api/teacher/courses/{course['id']}", headers=course["t"]).status_code == 204
    assert files() == []


def test_file_in_use_on_windows(client, course, monkeypatch):
    upload(client, course)

    def locked(*_args, **_kwargs):
        raise PermissionError("in use")

    monkeypatch.setattr(videos.os, "replace", locked)
    answer = upload(client, course, MP4 + b"new")
    assert answer.status_code == 409 and "being played" in answer.json()["detail"]
    assert len(files()) == 1                                          # the old video stays, no temporary file
