"""Admin-only routes: accounts (M2-P06) and health of the services and devices.

The role guard is attached to the router itself, so it runs before every
route in this group, including routes added in later tasks.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_ADMIN
from app.core.security import hash_password
from app.db.session import get_db
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.user import User
from app.schemas.admin import AccountCreate, AccountUpdate, NewPassword, Role, SystemStatusOut, UserListOut
from app.schemas.user import UserOut
from app.scripts import manage_user
from app.services import health
from app.services.speech import synthesize

logger = logging.getLogger("app.admin")

router = APIRouter(
    prefix="/api/admin",
    tags=["admin"],
    dependencies=[Depends(require_roles(ROLE_ADMIN))],
    responses=AUTH_RESPONSES,
)


@router.get("/profile", response_model=UserOut)
def admin_profile(current_user: User = Depends(get_current_user)):
    return current_user


# ---- Accounts ----

@router.get("/users", response_model=UserListOut)
def list_users(search: str = Query("", max_length=100), role: Role | None = None, active: bool | None = None,
               limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    """Accounts by name. search looks in name and email."""
    query = select(User)
    if search.strip():
        query = query.where(or_(User.name.icontains(search.strip(), autoescape=True), User.email.icontains(search.strip(), autoescape=True)))
    if role:
        query = query.where(User.role == role)
    if active is not None:
        query = query.where(User.is_active.is_(active))
    counts = {"teacher": 0, "student": 0, "admin": 0} | dict(db.execute(select(User.role, func.count()).group_by(User.role)).all())
    counts["disabled"] = db.scalar(select(func.count()).select_from(User).where(User.is_active.is_(False)))
    return UserListOut(users=db.scalars(query.order_by(User.name, User.id).limit(limit).offset(offset)).all(),
                       total=db.scalar(select(func.count()).select_from(query.subquery())), counts=counts)


def _account(db: Session, user_id: int) -> User:
    """An account the administrator may change. Administrator accounts are changed only on the server."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    if user.role == ROLE_ADMIN:
        raise HTTPException(status.HTTP_409_CONFLICT, "Administrator accounts are changed on the server with app.scripts.manage_user")
    return user


def _checked_password(password: str) -> str:
    try:
        manage_user.check_password(password)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return hash_password(password)


@router.post("/users", response_model=UserOut, status_code=201, responses={409: {"description": "Email is already used"}})
def create_user(payload: AccountCreate, admin: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Create a teacher or student account. Works also when public registration is closed."""
    name = payload.name.strip()
    if len(name) < 2:
        raise HTTPException(422, "Name must contain at least 2 characters")
    if manage_user.find(db, payload.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "A user with this email is already registered")
    user = User(name=name, email=payload.email.lower(), password_hash=_checked_password(payload.password), role=payload.role)
    db.add(user)
    db.commit()
    logger.info("Admin %s created %s account %s", admin.id, user.role, user.id)
    return user


@router.patch("/users/{user_id}", response_model=UserOut,
              responses={404: {"description": "User not found"}, 409: {"description": "Administrator, or the role has data"}})
def update_user(user_id: int, payload: AccountUpdate, admin: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Change name or role, or disable the account. A disabled user is signed out at once; nothing is deleted."""
    user = _account(db, user_id)
    if payload.role and payload.role != user.role:
        if db.scalar(select(Course.id).where(Course.teacher_id == user.id).limit(1)):
            raise HTTPException(status.HTTP_409_CONFLICT, "This teacher has courses. The role cannot be changed")
        if db.scalar(select(Enrollment.id).where(Enrollment.student_id == user.id).limit(1)):
            raise HTTPException(status.HTTP_409_CONFLICT, "This student is enrolled in courses. The role cannot be changed")
        user.role = payload.role
    if payload.name is not None:
        if len(payload.name.strip()) < 2:
            raise HTTPException(422, "Name must contain at least 2 characters")
        user.name = payload.name.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    logger.info("Admin %s changed account %s: %s", admin.id, user.id, ", ".join(sorted(payload.model_fields_set)))
    return user


@router.put("/users/{user_id}/password", status_code=204,
            responses={404: {"description": "User not found"}, 409: {"description": "Administrator account"}})
def set_password(user_id: int, payload: NewPassword, admin: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    """Set a new password for a user who forgot it."""
    user = _account(db, user_id)
    user.password_hash = _checked_password(payload.password)
    db.commit()
    logger.info("Admin %s set a new password for account %s", admin.id, user.id)


@router.delete("/users/{user_id}", status_code=204,
               responses={404: {"description": "User not found"}, 409: {"description": "Administrator, or a teacher with courses"}})
def delete_user(user_id: int, admin: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    """Delete an account for good, with the progress of a student. To keep the data, disable the account."""
    user = _account(db, user_id)
    if db.scalar(select(Course.id).where(Course.teacher_id == user.id).limit(1)):
        raise HTTPException(status.HTTP_409_CONFLICT, "This teacher has courses. Remove the courses first, or disable the account")
    db.delete(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Other data still needs this account. Disable it instead")
    logger.info("Admin %s deleted account %s", admin.id, user_id)


# ---- Health of services and devices ----

def get_check_llm():
    """The AI function of the full check (tests replace it with a fake)."""
    return health.ask_llm_once


def get_check_voice():
    """The voice function of the full check (tests replace it with a fake)."""
    return synthesize


@router.get("/system-status", response_model=SystemStatusOut)
def system_status(db: Session = Depends(get_db)):
    """Quick status. Nothing is sent to an online service."""
    return SystemStatusOut(services=health.services(db), devices=health.devices(db))


@router.post("/system-status/check", response_model=SystemStatusOut)
def full_check(ask=Depends(get_check_llm), synth=Depends(get_check_voice), db: Session = Depends(get_db)):
    """Full check: one short question to the AI and one short sentence to the voice service."""
    return SystemStatusOut(services=health.services(db, ask, synth), devices=health.devices(db))
