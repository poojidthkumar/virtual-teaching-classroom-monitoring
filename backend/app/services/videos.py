"""Lesson videos on the disk: media/videos/lesson-<id>-<time the lesson was made>.mp4 (M3-P01).

The time is in the name because a database may give the number of a deleted lesson to a new one,
and a new lesson must never show the video of an old one.
"""
import os
import secrets
import shutil
from pathlib import Path
from typing import BinaryIO

from app.core.config import get_settings
from app.models.lesson import Lesson

MAX_VIDEO_BYTES = 500 * 1024 * 1024


class VideoInUse(Exception):
    """Windows does not replace or delete a file that is being played."""


def is_mp4(head: bytes) -> bool:
    """From the first 12 bytes; the name and type sent by the browser are not trusted."""
    return len(head) == 12 and head[4:8] == b"ftyp" and head[8:12] != b"qt  "


def video_path(lesson: Lesson) -> Path:
    return Path(get_settings().video_dir) / f"lesson-{lesson.id}-{int(lesson.created_at.timestamp())}.mp4"


def save_video(lesson: Lesson, source: BinaryIO) -> Path:
    """Write next to the final file first, so a player never gets half a video."""
    path = video_path(lesson)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.stem}.{secrets.token_hex(4)}.part")
    try:
        with part.open("wb") as target:
            shutil.copyfileobj(source, target, 1024 * 1024)
        os.replace(part, path)
    except PermissionError as exc:
        raise VideoInUse from exc
    finally:
        part.unlink(missing_ok=True)
    return path


def remove_video(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except PermissionError as exc:
        raise VideoInUse from exc
