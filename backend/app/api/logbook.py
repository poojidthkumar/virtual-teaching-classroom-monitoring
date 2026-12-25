"""Logbook and tasks of a teacher and of the virtual teacher (review corrections, part 2)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_TEACHER
from app.db.session import get_db
from app.models.classroom import LogEntry, TeacherTask
from app.models.user import User
from app.schemas.classroom import LogbookOut, LogOut, SheetState, TaskIn, TaskOut, TaskUpdate
from app.services import logbook

router = APIRouter(prefix="/api/teacher", tags=["logbook"],
                   dependencies=[Depends(require_roles(ROLE_TEACHER))], responses=AUTH_RESPONSES)


@router.get("/logbook", response_model=LogbookOut)
def read_logbook(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The last 200 entries of the signed-in teacher. The Google Sheet holds all teachers."""
    own = LogEntry.teacher_id == current_user.id
    entries = db.scalars(select(LogEntry).where(own).order_by(LogEntry.id.desc()).limit(200)).all()
    tasks = db.scalars(select(TeacherTask).where(TeacherTask.teacher_id == current_user.id)
                       .order_by(TeacherTask.done_at.is_not(None), TeacherTask.due_date.is_(None), TeacherTask.due_date,
                                 TeacherTask.id.desc()).limit(200)).all()
    waiting = db.scalar(select(func.count(LogEntry.id)).where(own, LogEntry.sent.is_(False)))
    return LogbookOut(
        sheet=SheetState(configured=logbook.configured(), link=logbook.sheet["link"], error=logbook.sheet["error"], waiting=waiting),
        tasks=[TaskOut.model_validate(t) for t in tasks], entries=[LogOut.model_validate(e) for e in entries])


@router.post("/tasks", response_model=TaskOut, status_code=201)
def add_task(payload: TaskIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = TeacherTask(teacher_id=current_user.id, **payload.model_dump())
    db.add(task)
    logbook.record(db, current_user.id, "Task assigned", payload.course_name, f"{payload.assignee}: {payload.title}")
    db.commit()
    db.refresh(task)
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut, responses={404: {"description": "Task not found"}})
def change_task(task_id: int, payload: TaskUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.get(TeacherTask, task_id)
    if task is None or task.teacher_id != current_user.id:
        raise HTTPException(404, "Task not found")
    if payload.done != (task.done_at is not None):
        task.done_at = datetime.now(timezone.utc) if payload.done else None
        task.sent = False
        logbook.record(db, current_user.id, "Task finished" if payload.done else "Task opened again",
                       task.course_name, f"{task.assignee}: {task.title}")
        db.commit()
        db.refresh(task)
    return task
