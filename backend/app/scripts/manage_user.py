"""Create an account, or set a new password, on a server where registration is closed.

Run from the backend folder:
    python -m app.scripts.manage_user --email priya@example.com --name "Priya S" --role student
    python -m app.scripts.manage_user --email priya@example.com --new-password
    python -m app.scripts.manage_user --email priya@example.com --disable
    python -m app.scripts.manage_user --list

Passwords are asked for, so they never appear in the shell history.
"""
import argparse
import getpass
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers the models on Base.metadata)
from app.core.roles import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER
from app.core.security import MAX_PASSWORD_BYTES, hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User

MIN_PASSWORD = 10


def check_password(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"Password must contain at least {MIN_PASSWORD} characters")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must not exceed 72 bytes")
    if password.lower().startswith(("learnx", "password", "admin", "12345")):
        raise ValueError("This password is easy to guess")


def find(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def create(db: Session, name: str, email: str, password: str, role: str) -> User:
    email = TypeAdapter(EmailStr).validate_python(email).lower()
    if len(name.strip()) < 2:
        raise ValueError("Name must contain at least 2 characters")
    if find(db, email):
        raise ValueError("A user with this email already exists")
    check_password(password)
    user = User(name=name.strip(), email=email, password_hash=hash_password(password), role=role)
    db.add(user)
    db.commit()
    return user


def set_password(db: Session, email: str, password: str) -> User:
    user = find(db, email)
    if user is None:
        raise ValueError("No user with this email")
    check_password(password)
    user.password_hash = hash_password(password)
    db.commit()
    return user


def set_active(db: Session, email: str, active: bool) -> User:
    user = find(db, email)
    if user is None:
        raise ValueError("No user with this email")
    user.is_active = active
    db.commit()
    return user


def ask_password() -> str:
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Confirm password: "):
        raise ValueError("Passwords do not match")
    return password


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email")
    parser.add_argument("--name", default="")
    parser.add_argument("--role", choices=[ROLE_TEACHER, ROLE_STUDENT, ROLE_ADMIN])
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--new-password", action="store_true")
    action.add_argument("--disable", action="store_true")
    action.add_argument("--enable", action="store_true")
    action.add_argument("--list", action="store_true")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if args.list:
            for user in db.scalars(select(User).order_by(User.role, User.email)):
                print(f"{user.role:8} {'active  ' if user.is_active else 'disabled'} {user.email}  {user.name}")
            return 0
        try:
            if not args.email:
                raise ValueError("--email is required")
            if args.new_password:
                set_password(db, args.email, ask_password())
            elif args.disable or args.enable:
                set_active(db, args.email, args.enable)
            elif args.role:
                create(db, args.name, args.email, ask_password(), args.role)
            else:
                raise ValueError("Choose --role for a new account, or --new-password, --disable, --enable")
        except (ValueError, ValidationError) as exc:
            print(f"Error: {exc}")
            return 1
    print(f"Done: {args.email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
