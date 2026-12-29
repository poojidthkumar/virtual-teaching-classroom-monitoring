from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings

# bcrypt only uses the first 72 bytes of a password.
MAX_PASSWORD_BYTES = 72
VIDEO_TICKET_LIFE = timedelta(hours=4)      # longer than a class


def hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt and return it as a string for storage."""
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Check a plain-text password against a stored hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    user_id: int, role: str, expires_delta: timedelta | None = None, since: int | None = None
) -> str:
    """Create a signed JWT carrying the user id (sub) and role. since = time of the login, kept when it is renewed."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {"sub": str(user_id), "role": role, "iat": now, "exp": expire, "since": since or int(now.timestamp())}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and verify a JWT. Raises jwt.PyJWTError if invalid or expired."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "sub"]},
    )


def create_video_ticket(user_id: int, lesson_id: int) -> str:
    """A key for one user and one lesson video. The audience keeps it from being used as a login token."""
    settings = get_settings()
    payload = {"sub": str(user_id), "aud": f"video-{lesson_id}", "exp": datetime.now(timezone.utc) + VIDEO_TICKET_LIFE}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def read_video_ticket(ticket: str, lesson_id: int) -> int:
    """User id of the ticket. Raises jwt.PyJWTError if it is invalid, expired or for another lesson."""
    settings = get_settings()
    payload = jwt.decode(ticket, settings.secret_key, algorithms=[settings.jwt_algorithm],
                         audience=f"video-{lesson_id}", options={"require": ["exp", "sub", "aud"]})
    return int(payload["sub"])
