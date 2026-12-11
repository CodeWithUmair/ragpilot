# Session: 2026-12-11 Handoff system and RAG retrieval audit

- **Track**: T6 Retrieval quality and evals
- **Branch / commits**: `claude/hopeful-bohr-pigdra`, not committed yet
- **Confidence**: live

## Goal
Read the handoff and codebase, create a structured per-track handoff, and answer:
knowledge graph vs vector DB, and whether RagPilot has its own re-ranker.

## What changed
- Added `docs/handoff/` (README index, TEMPLATE, one file per past session).
- Linked it from `docs/HANDOFF.md` and `CLAUDE.md`.

## What I measured
- Nothing new. Read `backend/app/rag/retrieval.py`, `vector_store.py`, `graph.py`.
- Eval numbers below come from `backend/evals/runs/*.json` (2026-11-19, 42 questions).

## Findings
- **There is no model-based re-ranker.** `retrieval.rerank()` is a hand-written
  hybrid score: `cosine + 0.25 * keyword_overlap + small content-type prior`.
  It runs in Python after pgvector returns the top 40 by cosine.
- pgvector itself does no re-ranking. It only does nearest-neighbour search
  (`ORDER BY embedding <=> query`, HNSW index, cosine).
- No knowledge graph, no BM25 or `tsvector`, no Cohere or cross-encoder anywhere
  in the repo (grep for rerank, cohere, bm25, tsvector, neo4j, graphrag found only the above).
- `docs/ROADMAP.md` already lists hybrid search (tsvector + RRF) as a to-do.
- The eval can now judge any retrieval change: last two runs were identical
  (accuracy 0.917, retrieval hit 1.0, citation hit 0.833, hallucination 0.0).

## Decisions
- None taken. Open question for Umair: add a real reranker (cross-encoder or a
  hosted rerank API) only if the eval shows retrieval is the bottleneck. Today the
  retrieval hit rate is 1.0 on this question set, so the remaining misses are more
  likely generation or citation, not ranking. Check that before building anything.

## What broke or surprised me
- `docs/HANDOFF.md` was last updated 2026-09-29 and did not mention: crawl-page
  caps per plan, Pro gating of lead capture, Lemon Squeezy billing (10-01/10-02),
  the malware revert (11-16) or the eval script (11-19). Backfilled into `sessions/`.
- The user asked to scan other RAG apps on their laptop. No computer was attached
  to this session (folder list was empty), so that was not done.

## Open items
- [ ] Update `docs/HANDOFF.md` TL;DR and status board for Oct-Nov changes (billing, eval).
- [ ] Verify Lemon Squeezy webhook and checkout in production (not verified from git alone).
- [ ] Decide on reranking after reading `evals/runs` misses by category.
- [ ] Attach the laptop folder and audit the other RAG apps if wanted.

## State left behind
- Docs only. No code, env or process changes.
