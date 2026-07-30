"""create acquisition_jobs table

Revision ID: 0002
Revises: 0001
Create Date: 2026-07-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "acquisition_jobs",
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("batch_id", sa.String(length=36), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("job_id", name="pk_acquisition_jobs"),
    )
    op.create_index("ix_acquisition_jobs_batch_id", "acquisition_jobs", ["batch_id"], unique=False)
    op.create_index("ix_acquisition_jobs_status", "acquisition_jobs", ["status"], unique=False)
    op.create_index(
        "ix_acquisition_jobs_batch_status", "acquisition_jobs", ["batch_id", "status"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_acquisition_jobs_batch_status", table_name="acquisition_jobs")
    op.drop_index("ix_acquisition_jobs_status", table_name="acquisition_jobs")
    op.drop_index("ix_acquisition_jobs_batch_id", table_name="acquisition_jobs")
    op.drop_table("acquisition_jobs")
