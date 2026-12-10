"""Temporary endpoints that demonstrate role-based access control (M1-P04).

Real protected routes (courses, lessons, ...) replace these in M1-P05 and M1-P06.
"""
from fastapi import APIRouter, Depends

from app.core.deps import require_roles
from app.core.roles import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER
from app.models.user import User

router = APIRouter(prefix="/api/demo", tags=["rbac-demo"])


@router.get("/teacher")
def teacher_area(user: User = Depends(require_roles(ROLE_TEACHER))):
    return {"area": "teacher", "email": user.email, "role": user.role}


@router.get("/student")
def student_area(user: User = Depends(require_roles(ROLE_STUDENT))):
    return {"area": "student", "email": user.email, "role": user.role}


@router.get("/admin")
def admin_area(user: User = Depends(require_roles(ROLE_ADMIN))):
    return {"area": "admin", "email": user.email, "role": user.role}
