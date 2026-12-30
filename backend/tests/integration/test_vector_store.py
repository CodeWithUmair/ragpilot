"""PgVectorStore against a real Postgres + pgvector.

Skipped automatically when no migrated database is reachable.
"""

import math
import random
import uuid

import pytest
from sqlalchemy import delete, text

from app.db.models import KnowledgeVector
from app.db.session import SessionLocal, engine
from app.rag import vector_store
from app.rag.retrieval import RETRIEVAL_POOL
from app.rag.vector_store import PgVectorStore, VectorRecord

pytestmark = pytest.mark.asyncio

DIMS = 1024


async def _pgvector_version() -> str | None:
    try:
        async with engine.connect() as conn:
            await conn.execute(text('SELECT 1 FROM "KnowledgeVector" LIMIT 1'))
            return (await conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))).scalar()
    except Exception:
        return None


def _unit(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def _near(base: list[float], rng: random.Random) -> list[float]:
    return _unit([b + rng.gauss(0, 0.03) for b in base])


async def test_small_tenant_still_found_when_hnsw_index_is_used():
    version = await _pgvector_version()
    if version is None:
        pytest.skip("no migrated Postgres at DATABASE_URL")
    if not vector_store._version_at_least(version, (0, 8)):
        pytest.skip(f"pgvector {version} has no iterative index scans")

    rng = random.Random(7)
    query = _unit([rng.gauss(0, 1) for _ in range(DIMS)])
    elsewhere = _unit([rng.gauss(0, 1) for _ in range(DIMS)])
    big, small = f"big-{uuid.uuid4().hex[:8]}", f"small-{uuid.uuid4().hex[:8]}"

    async with SessionLocal() as db:
        store = PgVectorStore(db)
        try:
            # A big tenant whose chunks sit right next to the query fills every
            # slot of the plain HNSW scan; the small tenant's chunks sit far away.
            await store.upsert([VectorRecord(namespace=big, type="text", content=f"big {i}",
                                             embedding=_near(query, rng)) for i in range(300)])
            await store.upsert([VectorRecord(namespace=small, type="text", content=f"small {i}",
                                             embedding=_near(elsewhere, rng)) for i in range(5)])

            # Tiny test tables make Postgres prefer the namespace btree + sort,
            # which is exact. Production picks the HNSW index once the table
            # grows; disabling sorts forces that path here.
            await db.execute(text("SET LOCAL enable_sort = off"))
            matches = await store.search(query, small, RETRIEVAL_POOL)

            assert len(matches) == 5
            assert all(m.content.startswith("small") for m in matches)
            assert [m.score for m in matches] == sorted((m.score for m in matches), reverse=True)
        finally:
            await db.rollback()
            await db.execute(delete(KnowledgeVector).where(KnowledgeVector.namespace.in_([big, small])))
            await db.commit()
