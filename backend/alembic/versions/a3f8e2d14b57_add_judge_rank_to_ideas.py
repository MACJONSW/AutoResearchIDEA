"""add judge_rank to ideas table

Revision ID: a3f8e2d14b57
Revises: cdbb16721270
Create Date: 2026-03-15 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a3f8e2d14b57'
down_revision: Union[str, None] = 'cdbb16721270'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('ideas', sa.Column('judge_rank', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('ideas', 'judge_rank')
