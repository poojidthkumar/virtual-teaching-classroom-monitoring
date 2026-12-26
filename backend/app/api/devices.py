"""The classroom computer reports its camera, microphone, speaker and fan (M2-P06)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import AUTH_RESPONSES, get_current_user, require_roles
from app.core.roles import ROLE_ADMIN, ROLE_TEACHER
from app.db.session import get_db
from app.models.device import DeviceStatus
from app.models.user import User
from app.schemas.admin import DeviceKind, DeviceReport

router = APIRouter(prefix="/api/devices", tags=["devices"],
                   dependencies=[Depends(require_roles(ROLE_TEACHER, ROLE_ADMIN))], responses=AUTH_RESPONSES)


@router.put("/{kind}", status_code=204)
def report_device(kind: DeviceKind, payload: DeviceReport, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    """Store the result of a check. The administrator sees it in GET /api/admin/system-status."""
    device = db.scalar(select(DeviceStatus).where(DeviceStatus.kind == kind)) or DeviceStatus(kind=kind)
    device.working = payload.working
    device.detail = payload.detail.strip()
    device.checked_at = datetime.now(timezone.utc)
    device.checked_by = current_user.id
    db.add(device)
    db.commit()
