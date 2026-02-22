"""
Service module for managing Attachment entities.

Provides asynchronous functions for creating attachments and retrieving attachment lists
with optional tag-based filtering. Uses SQLAlchemy async session for database operations.
"""
from sqlalchemy import select
from app.services.task_service import enqueue_task
from sqlalchemy.orm import selectinload
from app.models import Attachment
from sqlalchemy.ext.asyncio import AsyncSession


async def create_attachment(attachment: Attachment, db: AsyncSession):
    """
    Create a new attachment in the database.

    The function adds the Attachment object to the session, commits the transaction,
    refreshes the object to load related files (using the 'files' relationship),
    and enqueues a background task via enqueue_task.

    Args:
        attachment (Attachment): The attachment object to create (not yet persisted).
        db (AsyncSession): SQLAlchemy async database session.

    Returns:
        None

    Raises:
        SQLAlchemyError: May raise database-related errors during commit or refresh.
    """
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment, ["files"])
    await enqueue_task(db, attachment.id)


async def get_attachments(tags: list[str] | None, db: AsyncSession):
    """
    Retrieve a list of attachments sorted by creation date (newest first).

    If a list of tags is provided, filters attachments to include only those
    whose tags array contains all specified tags (using PostgreSQL array contains
    operator). Always eagerly loads related files using selectinload.

    Args:
        tags (list[str] | None): List of tags to filter by. If None or empty list,
            no filtering is applied.
        db (AsyncSession): SQLAlchemy async database session.

    Returns:
        list[Attachment]: List of Attachment objects matching the criteria.
    """
    query = (
        select(Attachment)
        .options(selectinload(Attachment.files))
        .order_by(Attachment.created_at.desc())
    )

    query = query.where(Attachment.tags.contains(tags))
    result = await db.execute(query)
    return result.scalars().all()
