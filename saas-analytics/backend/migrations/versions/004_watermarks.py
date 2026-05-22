"""ETL watermarks table

Revision ID: 004
Revises: 003
Create Date: 2026-05-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "etl_watermarks",
        sa.Column("source_table", sa.String(100), primary_key=True),
        sa.Column("last_loaded_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("'1970-01-01T00:00:00Z'")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        schema="analytics",
    )


def downgrade() -> None:
    op.drop_table("etl_watermarks", schema="analytics")
