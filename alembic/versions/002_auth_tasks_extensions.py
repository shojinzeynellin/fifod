"""Add users table, comment/tags to attachments, processing_tasks table

Revision ID: 002
Revises: 001
Create Date: 2026-02-20

"""
import sqlalchemy
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sqlalchemy.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sqlalchemy.Column("username", sqlalchemy.String(64), nullable=False, unique=True),
        sqlalchemy.Column("hashed_password", sqlalchemy.String(255), nullable=False),
        sqlalchemy.Column(
            "created_at",
            sqlalchemy.DateTime(timezone=True),
            server_default=sqlalchemy.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_users_username", "users", ["username"])

    op.add_column(
        "attachments",
        sqlalchemy.Column("comment", sqlalchemy.Text, nullable=True),
    )
    op.add_column(
        "attachments",
        sqlalchemy.Column(
            "tags",
            postgresql.ARRAY(sqlalchemy.String),
            nullable=False,
            server_default="{}",
        ),
    )

    op.create_table(
        "processing_tasks",
        sqlalchemy.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sqlalchemy.Column(
            "attachment_id",
            postgresql.UUID(as_uuid=True),
            sqlalchemy.ForeignKey("attachments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sqlalchemy.Column(
            "status",
            sqlalchemy.String(32),
            nullable=False,
            server_default="pending",
        ),
        sqlalchemy.Column("result", sqlalchemy.Text, nullable=True),
        sqlalchemy.Column("error", sqlalchemy.Text, nullable=True),
        sqlalchemy.Column(
            "created_at",
            sqlalchemy.DateTime(timezone=True),
            server_default=sqlalchemy.func.now(),
            nullable=False,
        ),
        sqlalchemy.Column(
            "updated_at",
            sqlalchemy.DateTime(timezone=True),
            server_default=sqlalchemy.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_processing_tasks_attachment_id", "processing_tasks", ["attachment_id"])
    op.create_index("ix_processing_tasks_status", "processing_tasks", ["status"])


def downgrade() -> None:
    op.drop_table("processing_tasks")
    op.drop_column("attachments", "tags")
    op.drop_column("attachments", "comment")
    op.drop_table("users")
