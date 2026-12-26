from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserOut

DeviceKind = Literal["camera", "microphone", "speaker", "hologram_fan"]
Role = Literal["teacher", "student"]        # administrators are made on the server with app.scripts.create_admin


class UserListOut(BaseModel):
    users: list[UserOut]
    total: int                      # that match the filters
    counts: dict[str, int]          # all accounts: teacher, student, admin, disabled


class AccountCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(max_length=128)
    role: Role


class AccountUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    role: Role | None = None
    is_active: bool | None = None


class NewPassword(BaseModel):
    password: str = Field(max_length=128)


class DeviceReport(BaseModel):
    working: bool
    detail: str = Field(default="", max_length=255)


class DeviceOut(BaseModel):
    kind: str
    name: str
    status: Literal["ok", "problem", "off", "unknown"]      # off = not set up, unknown = never or too long ago checked
    message: str
    checked_at: datetime | None = None


class SystemStatusOut(BaseModel):
    services: list[DeviceOut]
    devices: list[DeviceOut]
