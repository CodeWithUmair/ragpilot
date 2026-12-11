"""add KnowledgeVector.contentTsv (full-text search for hybrid retrieval)

Revision ID: 0005_content_tsv
Revises: 0004_user_subscription_id
Create Date: 2026-12-11

A STORED generated column, so no ingest code changes and existing rows are
filled by the ALTER itself. The GIN index serves the keyword half of hybrid
search (rag/vector_store.py::search_text). Idempotent per the 0001 convention.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_content_tsv"
down_revision: str | Sequence[str] | None = "0004_user_subscription_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        'ALTER TABLE "KnowledgeVector" ADD COLUMN IF NOT EXISTS "contentTsv" tsvector '
        "GENERATED ALWAYS AS (to_tsvector('english', content)) STORED"
    )
    op.execute(
        'CREATE INDEX IF NOT EXISTS "KnowledgeVector_contentTsv_idx" '
        'ON "KnowledgeVector" USING gin ("contentTsv")'
    )


def downgrade() -> None:
    op.execute('DROP INDEX IF EXISTS "KnowledgeVector_contentTsv_idx"')
    op.execute('ALTER TABLE "KnowledgeVector" DROP COLUMN IF EXISTS "contentTsv"')
