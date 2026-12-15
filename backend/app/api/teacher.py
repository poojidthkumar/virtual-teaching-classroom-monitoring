"""Teacher-only routes.

The role guard is attached to the router itself, so it runs before every
route in this group, including routes added in later tasks.
"""
from fastapi import APIRouter, Depends

from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(
    prefix="/api/teacher",
    tags=["teacher"],
    dependencies=[Depends(require_roles(ROLE_TEACHER))],
    responses=AUTH_RESPONSES,
)


@router.get("/profile", response_model=UserOut)
def teacher_profile(current_user: User = Depends(get_current_user)):
    return current_user
