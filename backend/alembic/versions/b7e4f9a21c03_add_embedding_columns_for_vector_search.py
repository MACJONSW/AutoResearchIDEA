"""add embedding columns for vector search

Revision ID: b7e4f9a21c03
Revises: a3f8e2d14b57
Create Date: 2026-03-15 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e4f9a21c03"
down_revision: Union[str, None] = "a3f8e2d14b57"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add embedding columns using raw SQL (pgvector type)
    op.execute("ALTER TABLE memories ADD COLUMN IF NOT EXISTS embedding vector(1024)")
    op.execute("ALTER TABLE papers ADD COLUMN IF NOT EXISTS embedding vector(1024)")
    op.execute("ALTER TABLE ideas ADD COLUMN IF NOT EXISTS embedding vector(1024)")

    # Create HNSW indexes for fast nearest-neighbor search
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_memories_embedding "
        "ON memories USING hnsw (embedding vector_cosine_ops)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_papers_embedding "
        "ON papers USING hnsw (embedding vector_cosine_ops)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_ideas_embedding "
        "ON ideas USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_ideas_embedding")
    op.execute("DROP INDEX IF EXISTS idx_papers_embedding")
    op.execute("DROP INDEX IF EXISTS idx_memories_embedding")
    op.execute("ALTER TABLE ideas DROP COLUMN IF EXISTS embedding")
    op.execute("ALTER TABLE papers DROP COLUMN IF EXISTS embedding")
    op.execute("ALTER TABLE memories DROP COLUMN IF EXISTS embedding")
