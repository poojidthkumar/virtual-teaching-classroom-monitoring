"""Create an administrator account (admins cannot register through the public API).

Run from the backend folder:
    python -m app.scripts.create_admin --name "Admin" --email admin@example.com

The password is requested interactively so it never appears in the shell history.
"""
import argparse
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers the models on Base.metadata)
from app.core.roles import ROLE_ADMIN
from app.core.security import MAX_PASSWORD_BYTES, hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User


def create_admin_user(db: Session, name: str, email: str, password: str) -> User:
    """Create an admin user. Raises ValueError for invalid input or duplicates."""
    email = TypeAdapter(EmailStr).validate_python(email).lower()
    if len(name.strip()) < 2:
        raise ValueError("Name must contain at least 2 characters")
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must not exceed 72 bytes")
    if db.scalar(select(User).where(User.email == email)):
        raise ValueError("A user with this email already exists")
    user = User(
        name=name.strip(),
        email=email,
        password_hash=hash_password(password),
        role=ROLE_ADMIN,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an administrator account")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Confirm password: "):
        print("Passwords do not match")
        return 1

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        try:
            user = create_admin_user(db, args.name, args.email, password)
        except (ValueError, ValidationError) as exc:
            print(f"Error: {exc}")
            return 1
    print(f"Admin created: {user.email} (id={user.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
EOFcat > backend/app/scripts/create_admin.py <<'EOF'
"""Create an administrator account (admins cannot register through the public API).

Run from the backend folder:
    python -m app.scripts.create_admin --name "Admin" --email admin@example.com

The password is requested interactively so it never appears in the shell history.
"""
import argparse
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers the models on Base.metadata)
from app.core.roles import ROLE_ADMIN
from app.core.security import MAX_PASSWORD_BYTES, hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User


def create_admin_user(db: Session, name: str, email: str, password: str) -> User:
    """Create an admin user. Raises ValueError for invalid input or duplicates."""
    email = TypeAdapter(EmailStr).validate_python(email).lower()
    if len(name.strip()) < 2:
        raise ValueError("Name must contain at least 2 characters")
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must not exceed 72 bytes")
    if db.scalar(select(User).where(User.email == email)):
        raise ValueError("A user with this email already exists")
    user = User(
        name=name.strip(),
        email=email,
        password_hash=hash_password(password),
        role=ROLE_ADMIN,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an administrator account")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Confirm password: "):
        print("Passwords do not match")
        return 1

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        try:
            user = create_admin_user(db, args.name, args.email, password)
        except (ValueError, ValidationError) as exc:
            print(f"Error: {exc}")
            return 1
    print(f"Admin created: {user.email} (id={user.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
