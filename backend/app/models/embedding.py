"""Embedding ORM models — pgvector-backed tables for semantic search."""

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base, TimestampMixin, UUIDMixin

EMBEDDING_DIM = 1024


class PaperEmbedding(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "paper_embeddings"

    paper_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("papers.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    text_preview: Mapped[str | None] = mapped_column(Text, nullable=True)


class IdeaEmbedding(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "idea_embeddings"

    idea_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("ideas.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    text_preview: Mapped[str | None] = mapped_column(Text, nullable=True)


class MemoryEmbedding(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "memory_embeddings"

    memory_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("memories.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    text_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
