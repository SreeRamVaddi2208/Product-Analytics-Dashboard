"""Add role column to app_users

Revision ID: 005
Revises: 004
Create Date: 2026-05-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("app_users", sa.Column("role", sa.String(20), server_default="viewer", nullable=False))


def downgrade() -> None:
    op.drop_column("app_users", "role")
