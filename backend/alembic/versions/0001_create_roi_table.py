"""create roi_records table

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "roi_records",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("session_id", sa.String(64), nullable=False),
        sa.Column("roi_x", sa.Integer(), nullable=False),
        sa.Column("roi_y", sa.Integer(), nullable=False),
        sa.Column("roi_width", sa.Integer(), nullable=False),
        sa.Column("roi_height", sa.Integer(), nullable=False),
        sa.Column("frame_width", sa.Integer(), nullable=False),
        sa.Column("frame_height", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column(
            "detected_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_roi_records_session_id",
        "roi_records",
        ["session_id"],
    )

    op.create_index(
        "ix_roi_records_session_detected",
        "roi_records",
        ["session_id", "detected_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_roi_records_session_detected", table_name="roi_records")
    op.drop_index("ix_roi_records_session_id", table_name="roi_records")
    op.drop_table("roi_records")