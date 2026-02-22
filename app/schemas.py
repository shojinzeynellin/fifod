import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: uuid.UUID
    username: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DeviceOut(BaseModel):
    """Publicly exposed device fields as per spec."""
    serial: str
    model: str
    version: str
    notes: str | None = None


class FileInfo(BaseModel):
    name: str
    size: int       # bytes
    modified_at: datetime


class AttachmentCreate(BaseModel):
    deviceId: str
    fileNames: list[str] = Field(min_length=1)
    comment: str | None = None
    tags: list[str] = Field(default_factory=list)


class AttachmentFileOut(BaseModel):
    file_name: str

    model_config = {"from_attributes": True}


class AttachmentOut(BaseModel):
    id: uuid.UUID
    device_serial: str
    comment: str | None
    tags: list[str]
    created_at: datetime
    files: list[AttachmentFileOut]

    model_config = {"from_attributes": True}


class TaskOut(BaseModel):
    id: uuid.UUID
    attachment_id: uuid.UUID
    status: str
    result: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
