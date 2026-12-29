"""Store and play the video of a lesson (M3-P01).

A <video> element cannot send the login token. The page first asks for the address of the video
with its token; the address holds a ticket for this user and this lesson only.
"""
from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.lesson_review import _own_lesson, _status
from app.api.student_learning import _enrollment
from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_STUDENT, ROLE_TEACHER
from app.core.security import create_video_ticket, read_video_ticket
from app.db.session import get_db
from app.models.lesson import LESSON_APPROVED, Lesson
from app.models.user import User
from app.schemas.lesson import LessonVideoOut
from app.services.videos import MAX_VIDEO_BYTES, VideoInUse, is_mp4, remove_video, save_video, video_path

router = APIRouter(prefix="/api", tags=["lesson video"])
teacher_only = [Depends(require_roles(ROLE_TEACHER))]
IN_USE = "The video is being played. Stop it and try again"


def _lesson_to_watch(db: Session, lesson_id: int, user: User) -> Lesson:
    """The teacher of the course, or an enrolled student once the lesson is approved. Otherwise 404."""
    lesson = db.get(Lesson, lesson_id)
    if lesson is not None:
        course = lesson.topic.course
        if user.role == ROLE_TEACHER and course.teacher_id == user.id:
            return lesson
        if (user.role == ROLE_STUDENT and _status(lesson) == LESSON_APPROVED
                and _enrollment(db, course.id, user.id) is not None):
            return lesson
    raise HTTPException(404, "Lesson not found")


def _out(lesson: Lesson, user: User) -> LessonVideoOut:
    path = video_path(lesson)
    if not path.is_file():
        raise HTTPException(404, "This lesson has no video yet")
    stat = path.stat()
    return LessonVideoOut(
        lesson_id=lesson.id, size_bytes=stat.st_size, saved_at=datetime.fromtimestamp(stat.st_mtime, timezone.utc),
        url=f"/api/lessons/{lesson.id}/video/file?ticket={create_video_ticket(user.id, lesson.id)}",
    )


@router.put("/teacher/lessons/{lesson_id}/video", response_model=LessonVideoOut, dependencies=teacher_only,
            responses={**AUTH_RESPONSES, 404: {"description": "Lesson not found"},
                       409: {"description": "Lesson not approved, or the video is being played"},
                       413: {"description": "Larger than 500 MB"}, 422: {"description": "Not an MP4 video"}})
def upload_video(lesson_id: int, file: UploadFile = File(description="MP4, up to 500 MB"),
                 current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Store the video of an approved lesson. An older video of the lesson is replaced."""
    lesson = _own_lesson(db, lesson_id, current_user)
    if _status(lesson) != LESSON_APPROVED:
        raise HTTPException(409, "Approve the lesson before adding its video")
    if (file.size or 0) > MAX_VIDEO_BYTES:
        raise HTTPException(413, "The video is larger than 500 MB")
    head = file.file.read(12)
    file.file.seek(0)
    if not is_mp4(head):
        raise HTTPException(422, "Choose an MP4 video")
    try:
        save_video(lesson, file.file)
    except VideoInUse as exc:
        raise HTTPException(409, IN_USE) from exc
    return _out(lesson, current_user)


@router.delete("/teacher/lessons/{lesson_id}/video", status_code=204, dependencies=teacher_only,
               responses={**AUTH_RESPONSES, 404: {"description": "Lesson not found"},
                          409: {"description": "The video is being played"}})
def delete_video(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        remove_video(video_path(_own_lesson(db, lesson_id, current_user)))
    except VideoInUse as exc:
        raise HTTPException(409, IN_USE) from exc


@router.get("/lessons/{lesson_id}/video", response_model=LessonVideoOut,
            responses={**AUTH_RESPONSES, 404: {"description": "No such lesson, or it has no video yet"}})
def lesson_video(lesson_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Size and address of the video. The address works for 4 hours."""
    return _out(_lesson_to_watch(db, lesson_id, current_user), current_user)


@router.get("/lessons/{lesson_id}/video/file", response_class=FileResponse,
            responses={206: {"description": "The requested part of the video"},
                       401: {"description": "Ticket missing, wrong or expired"},
                       404: {"description": "No such lesson, or it has no video yet"}})
def video_file(lesson_id: int, ticket: str = "", db: Session = Depends(get_db)):
    """The MP4. Supports the Range header, so a player can jump to any time."""
    try:
        user = db.get(User, read_video_ticket(ticket, lesson_id))
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(401, "The address of the video has expired. Open the lesson again") from exc
    if user is None or not user.is_active:
        raise HTTPException(401, "The address of the video has expired. Open the lesson again")
    path = video_path(_lesson_to_watch(db, lesson_id, user))
    if not path.is_file():
        raise HTTPException(404, "This lesson has no video yet")
    return FileResponse(path, media_type="video/mp4")
