"""Last known state of the devices in the classroom (M2-P06).

The server cannot see a camera or a fan. The computer in the classroom checks them and reports the result.
"""
from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import BaseModel, UtcDateTime


class DeviceStatus(BaseModel):
    __tablename__ = "device_status"

    kind: Mapped[str] = mapped_column(String(20), unique=True)      # camera, microphone, speaker, hologram_fan
    working: Mapped[bool]
    detail: Mapped[str] = mapped_column(String(255), default="")
    checked_at: Mapped[datetime] = mapped_column(UtcDateTime())
    checked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
