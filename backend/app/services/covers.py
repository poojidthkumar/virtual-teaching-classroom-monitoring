"""Course cover pictures, stored in media/covers under a random name."""
import re
import secrets
from pathlib import Path

from app.core.config import get_settings

MAX_COVER_BYTES = 3 * 1024 * 1024
NAME = re.compile(r"[0-9a-f]{32}\.(?:jpg|png|webp)")


def picture_type(data: bytes) -> str | None:
    """From the first bytes of the file; the name and type sent by the browser are not trusted."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return "webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None


def folder() -> Path:
    return Path(get_settings().cover_dir)


def save_cover(data: bytes, kind: str) -> str:
    name = f"{secrets.token_hex(16)}.{kind}"
    folder().mkdir(parents=True, exist_ok=True)
    (folder() / name).write_bytes(data)
    return name


def remove_cover(name: str | None) -> None:
    if name and NAME.fullmatch(name):
        (folder() / name).unlink(missing_ok=True)


def cover_url(name: str | None) -> str | None:
    return f"/api/public/covers/{name}" if name else None
