from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import Attachment, AttachmentFile, User
from app.schemas import AttachmentCreate, AttachmentOut
from app.services import device_service, file_service
from app.services import db_service

router = APIRouter(prefix="/attachments", tags=["Attachments"])


@router.post("", response_model=AttachmentOut, status_code=201)
async def create_attachment(
    body: AttachmentCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """
    Bind one or more files to a device.

    - Device must exist in the external API and be free/ready.
    - Each file must exist in the server file directory.
    - Optional fields: `comment` (text) and `tags` (array of strings).
    - A background processing task is enqueued for each attachment (task 4.2).
    """
    try:
        exists = await device_service.device_exists(body.deviceId)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Could not verify device: {e}")

    if not exists:
        raise HTTPException(
            status_code=404,
            detail=f"Device '{body.deviceId}' not found or not available. Please be shure you entered serial number for deviceId",
        )

    missing = [
        name for name in body.fileNames if not await file_service.file_exists(name)
    ]
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"Files not found in directory: {missing}",
        )

    attachment = Attachment(
        device_serial=body.deviceId,
        comment=body.comment,
        tags=body.tags or [],
    )
    attachment.files = [AttachmentFile(file_name=name) for name in body.fileNames]
    await db_service.create_attachment(attachment, db)

    return attachment


@router.get("", response_model=list[AttachmentOut])
async def list_attachments(
    tags: Annotated[list[str] | None, Query(alias="tag")] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """
    Return all attachments, optionally filtered by one or more tags.

    Filter by tag:
        GET /api/attachments?tag=important&tag=reviewed

    Only attachments that contain ALL of the provided tags are returned.
    """

    result = await db_service.get_attachments(tags, db)
    return result
