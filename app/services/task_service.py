"""
Background task runner for processing attachments.

Rules (per spec):
- At most MAX_CONCURRENT_TASKS tasks run simultaneously (asyncio.Semaphore).
- On service restart, any tasks left in PENDING or IN_PROGRESS state are
  marked FAILED with an explanatory error message.
- Each task simulates image processing (resize + watermark) with a realistic delay.
"""
import asyncio
import logging
import random
import uuid
from typing import Sequence
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models import ProcessingTask, TaskStatus

logger = logging.getLogger(__name__)

_semaphore: asyncio.Semaphore | None = None


def get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_TASKS)
    return _semaphore


async def fail_stale_tasks() -> None:
    """
    Called once at startup. Marks every PENDING or IN_PROGRESS task as FAILED,
    because the previous process was killed before they could finish.
    """
    async with AsyncSessionLocal() as db:
        stale_statuses = [TaskStatus.PENDING, TaskStatus.IN_PROGRESS]
        result = await db.execute(
            select(ProcessingTask).where(ProcessingTask.status.in_(stale_statuses))
        )
        stale = result.scalars().all()

        if not stale:
            return

        now = datetime.now(tz=timezone.utc)
        for task in stale:
            task.status = TaskStatus.FAILED
            task.error = (
                "Service was restarted before this task could complete. "
                "Please re-submit the attachment to trigger a new task."
            )
            task.updated_at = now

        await db.commit()
        logger.warning("Marked %d stale task(s) as FAILED after restart.", len(stale))


async def _simulate_processing(task_id: uuid.UUID) -> str:
    """
    Mimic a slow image-processing pipeline:
      1. Decode image headers     (0.5 – 1 s)
      2. Resize to target dims    (1 – 3 s)
      3. Apply watermark          (0.5 – 2 s)
      4. Re-encode & save         (0.5 – 1 s)
    Returns a human-readable summary of what was "done".
    """
    steps = [
        ("Decoding image headers", 0.5, 1.0),
        ("Resizing to 1920×1080", 1.0, 3.0),
        ("Applying watermark overlay", 0.5, 2.0),
        ("Re-encoding and saving output", 0.5, 1.0),
    ]
    log_lines: list[str] = []
    for description, lo, hi in steps:
        duration = random.uniform(lo, hi)
        logger.debug("[Task %s] %s (%.1f s)", task_id, description, duration)
        await asyncio.sleep(duration)
        log_lines.append(f"✓ {description} ({duration:.1f} s)")

    return "\n".join(log_lines)


async def _run_task(task_id: uuid.UUID) -> None:
    """
    Acquire the global semaphore (blocks if MAX_CONCURRENT_TASKS are busy),
    then execute the task and persist its final status to the database.
    """
    sem = get_semaphore()
    async with sem:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ProcessingTask).where(ProcessingTask.id == task_id)
            )
            task = result.scalar_one_or_none()
            if task is None:
                logger.error("Task %s not found in DB — skipping.", task_id)
                return
            task.status = TaskStatus.IN_PROGRESS
            task.updated_at = datetime.now(tz=timezone.utc)
            await db.commit()

        logger.info("Task %s started.", task_id)

        try:
            result_text = await _simulate_processing(task_id)
            final_status = TaskStatus.COMPLETED
            error_text = None
        except Exception as exc:
            result_text = None
            final_status = TaskStatus.FAILED
            error_text = str(exc)
            logger.exception("Task %s failed.", task_id)

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ProcessingTask).where(ProcessingTask.id == task_id)
            )
            task = result.scalar_one_or_none()
            if task:
                task.status = final_status
                task.result = result_text
                task.error = error_text
                task.updated_at = datetime.now(tz=timezone.utc)
                await db.commit()

        logger.info("Task %s finished with status: %s", task_id, final_status)


async def enqueue_task(db: AsyncSession, attachment_id: uuid.UUID) -> ProcessingTask:
    """
    Create a ProcessingTask record in PENDING state and schedule it as an
    asyncio background task. Returns the task record immediately.
    """
    task = ProcessingTask(attachment_id=attachment_id)
    db.add(task)
    await db.commit()
    await db.refresh(task)

    asyncio.create_task(_run_task(task.id))

    logger.info("Task %s enqueued for attachment %s.", task.id, attachment_id)
    return task


async def get_task(task_id: uuid.UUID, db: AsyncSession) -> ProcessingTask | None:
    """
    Retrieve a single processing task by its ID.

    Args:
        task_id (uuid.UUID): Unique identifier of the task.
        db (AsyncSession): SQLAlchemy async database session.

    Returns:
        ProcessingTask | None: The task object if found, None otherwise.
    """
    result = await db.execute(
        select(ProcessingTask).where(ProcessingTask.id == task_id)
    )
    task = result.scalar_one_or_none()
    return task


async def get_tasks(db: AsyncSession) -> Sequence[ProcessingTask]:
    """
    Retrieve all processing tasks, ordered by creation date (newest first).

    Args:
        db (AsyncSession): SQLAlchemy async database session.

    Returns:
        Sequence[ProcessingTask]: List of all tasks in descending creation order.
    """
    result = await db.execute(
        select(ProcessingTask).order_by(ProcessingTask.created_at.desc())
    )
    return result.scalars().all()
