"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-02-20

"""
from alembic import op
import sqlalchemy
from sqlalchemy.dialects import postgresql

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "attachments",
        sqlalchemy.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sqlalchemy.Column("device_serial", sqlalchemy.String(64), nullable=False, index=True),
        sqlalchemy.Column(
            "created_at",
            sqlalchemy.DateTime(timezone=True),
            server_default=sqlalchemy.func.now(),
            nullable=False,
        ),
    )

    op.create_table(
        "attachment_files",
        sqlalchemy.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sqlalchemy.Column(
            "attachment_id",
            postgresql.UUID(as_uuid=True),
            sqlalchemy.ForeignKey("attachments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sqlalchemy.Column("file_name", sqlalchemy.String(512), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("attachment_files")
    op.drop_table("attachments")
