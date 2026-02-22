from sqlalchemy import select
from app.services.task_service import enqueue_task
from sqlalchemy.orm import selectinload
from app.models import Attachment
from sqlalchemy.ext.asyncio import AsyncSession


async def create_attachment(attachment: Attachment, db: AsyncSession):
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment, ["files"])
    await enqueue_task(db, attachment.id)


async def get_attachments(tags: list[str] | None, db: AsyncSession):
    query = (
        select(Attachment)
        .options(selectinload(Attachment.files))
        .order_by(Attachment.created_at.desc())
    )

    query = query.where(Attachment.tags.contains(tags))
    result = await db.execute(query)
    return result.scalars().all()
