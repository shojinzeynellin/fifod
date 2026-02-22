"""
Database models for the application.

This module defines SQLAlchemy ORM models for users, attachments, files,
and processing tasks. All models use UUID primary keys and include
timestamps for creation and updates where appropriate.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    """
    User model for authentication and authorization.

    Stores user credentials and basic information. Passwords are stored
    as hashed values, never in plain text.

    Attributes:
        id (uuid.UUID): Primary key, auto-generated UUID.
        username (str): Unique username for login (max 64 chars).
        hashed_password (str): Bcrypt or similar hashed password (max 255 chars).
        created_at (datetime): Timestamp when user was created (timezone-aware).

    Table name:
        users

    Indexes:
        - username (unique index)
    """
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Attachment(Base):
    """
    Attachment model representing a group of uploaded files.

    An attachment can contain multiple files (e.g., photos from a device)
    and has associated metadata like device serial number, comment, and tags.
    Each attachment can have multiple processing tasks.

    Attributes:
        id (uuid.UUID): Primary key, auto-generated UUID.
        device_serial (str): Serial number of the source device (max 64 chars).
        comment (str | None): Optional user comment/text description.
        tags (list[str]): Array of string tags for categorization.
        created_at (datetime): Timestamp when attachment was created.

    Relationships:
        files (list[AttachmentFile]): Related files belonging to this attachment.
            Cascades delete: removing attachment deletes all its files.
        tasks (list[ProcessingTask]): Processing tasks for this attachment.
            Cascades delete: removing attachment deletes all its tasks.

    Table name:
        attachments

    Indexes:
        - device_serial (non-unique index)
    """
    __tablename__ = "attachments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    device_serial: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    files: Mapped[list["AttachmentFile"]] = relationship(
        back_populates="attachment", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["ProcessingTask"]] = relationship(
        back_populates="attachment", cascade="all, delete-orphan"
    )


class AttachmentFile(Base):
    """
    Represents a single file belonging to an attachment.

    Files are always associated with a parent attachment and cannot exist
    independently. Stores only metadata (file name), actual file content
    is stored elsewhere (filesystem, S3, etc.).

    Attributes:
        id (uuid.UUID): Primary key, auto-generated UUID.
        attachment_id (uuid.UUID): Foreign key to parent attachment.
        file_name (str): Original filename or stored path (max 512 chars).

    Relationships:
        attachment (Attachment): The parent attachment that owns this file.

    Table name:
        attachment_files

    Foreign Keys:
        - attachment_id -> attachments.id (CASCADE on delete)
    """
    __tablename__ = "attachment_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    attachment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("attachments.id", ondelete="CASCADE"), nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)

    attachment: Mapped["Attachment"] = relationship(back_populates="files")


class TaskStatus:
    """
    Constants for processing task status values.

    This class defines the possible states a ProcessingTask can be in.
    Used to ensure consistency when setting and checking task status.

    Attributes:
        PENDING (str): Task is created but not yet started.
        IN_PROGRESS (str): Task is currently being processed.
        COMPLETED (str): Task finished successfully with result.
        FAILED (str): Task failed with error message.
    """
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ProcessingTask(Base):
    """
    Model for background processing tasks on attachments.

    Tracks the status and result of asynchronous image processing operations.
    Each task is associated with exactly one attachment and can be in one
    of four states (see TaskStatus constants).

    Attributes:
        id (uuid.UUID): Primary key, auto-generated UUID.
        attachment_id (uuid.UUID): Foreign key to the attachment being processed.
        status (str): Current task status (pending/in_progress/completed/failed).
        result (str | None): Processing result summary if completed.
        error (str | None): Error message if failed.
        created_at (datetime): Timestamp when task was created.
        updated_at (datetime): Timestamp when task was last updated.

    Relationships:
        attachment (Attachment): The attachment being processed.

    Table name:
        processing_tasks

    Indexes:
        - attachment_id (non-unique index)
        - status (non-unique index)

    Foreign Keys:
        - attachment_id -> attachments.id (CASCADE on delete)
    """
    __tablename__ = "processing_tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    attachment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("attachments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=TaskStatus.PENDING, index=True
    )
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    attachment: Mapped["Attachment"] = relationship(back_populates="tasks")
