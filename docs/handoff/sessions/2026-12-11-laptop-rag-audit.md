# Session: 2026-12-11 Hybrid eval on the laptop and RAG audit of other apps

- **Track**: T6 Retrieval quality and evals
- **Branch / commits**: `claude/hopeful-bohr-pigdra`, tested at `c695e5d`
- **Confidence**: live

## Goal
Run the eval, dense-only against hybrid search, and decide on `HYBRID_SEARCH`. Then read
the other RAG apps on the laptop (read only) and note what RagPilot could copy.

## What changed
- No code changes. Added four eval runs under `backend/evals/runs/` and this note.
- The local dev database (Docker, port 5433) is now at migration `0005_content_tsv`.
- The `eval-decryptedlabs` namespace was re-indexed: 44 pages, 980 chunks.

## What I measured
- `uv run ruff check .`: clean.
- `uv run pytest -q`: 267 passed against a throwaway database. Without `DATABASE_URL` in
  the shell it is 255 passed, 12 skipped.
- 42 questions per run, `gpt-4o-mini`, judge `gpt-4.1`. The old baseline is the last
  2026-11-19 run, taken on an older index of the site.

| Metric | Old 11-19 | Dense 1 | Dense 2 | Hybrid 1 | Hybrid 2 |
|---|---|---|---|---|---|
| accuracy | 0.917 | 0.929 | 0.893 | 0.929 | 0.929 |
| fully_correct (of 42) | 36 | 36 | 33 | 36 | 36 |
| retrieval_hit_rate | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| citation_hit_rate | 0.833 | 0.833 | 0.833 | 0.833 | 0.833 |
| hallucination_rate | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| ttft p50 (s) | 1.31 | 1.67 | 1.54 | 1.50 | 1.44 |
| ttft p95 (s) | 1.65 | 2.80 | 2.16 | 1.97 | 5.03 |
| cost_per_100_usd | 0.0241 | 0.0247 | 0.0247 | 0.0247 | 0.0248 |
| accuracy, answerable (30) | 0.883 | 0.900 | 0.850 | 0.900 | 0.900 |
| accuracy, decline (6) | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| accuracy, follow_up (3) | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| accuracy, trap (3) | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

Run files: `2026-12-11T132911Z` and `133149Z` (dense), `133418Z` and `133731Z` (hybrid).

Questions whose verdict changed between today's four runs (C correct, P partial):

| ID | Question | Dense 1 | Dense 2 | Hybrid 1 | Hybrid 2 |
|---|---|---|---|---|---|
| a05 | What kinds of AI agents can you build? | C | P | C | C |
| a06 | Can your AI support agent hand cases to a human? | C | P | C | C |
| a15 | Which regulations does Penthian comply with? | P | C | C | C |
| a23 | Do you have an ABI encoder? | C | P | C | P |
| a25 | How quickly do you respond to the contact form? | C | P | P | C |

Against the old baseline: `a19` (chains your Solidity developers work on) went from
correct to partial, and `a22` (factor for Gwei) from incorrect to partial, in all four runs.

Partial in all four of today's runs: `a12`, `a19`, `a22`, `a24`, `a30`.

## Decisions
- **Keep `HYBRID_SEARCH` off.** The hybrid mean (0.929) is 0.018 above the dense mean
  (0.911), but the two dense runs alone differ by 0.036, and one of them also scored
  0.929. The gain is inside the noise. Hallucination did not rise.
- Hybrid gave no question a verdict that the dense runs had not also given. It changed
  the set of source pages in context for 7 questions (`a01`, `a19`, `a24`, `d05`, `d06`,
  `t01`, `t02`), and none of those changed verdict.
- No constants in `app/rag/retrieval.py` were touched.

## What broke or surprised me
- This eval cannot show a retrieval gain: retrieval hit rate is already 1.0. It is
  counted per page, so it does not show whether the right chunk reached the model.
- Hybrid run 2 had a slow tail (ttft p95 5.03 s). Hybrid run 1 was 1.97 s, so one run
  is not enough to blame hybrid search. Cause not checked.

## RAG audit of the other apps

Searched source files under the laptop projects root (dependency and build folders
skipped, `.env` files not opened, nothing run). Two other apps do retrieval. A few more
call an LLM or use LangGraph, but I found no document retrieval in the ones I checked.
No other project mentions Qdrant, Weaviate, Chroma, LanceDB, FAISS, Milvus, LlamaIndex,
Cohere, a cross-encoder, BM25, tsvector or Neo4j.

### chatbase-clone
- **Stack**: TypeScript backend with Prisma and Postgres (RagPilot's predecessor).
  LangGraph is a dependency, but `src/graph/chatbot.graph.ts` is a TODO stub.
- **Vector DB**: pgvector, `vector(1024)`.
- **Embeddings**: `text-embedding-3-small`, 1024 dims.
- **Chunking**: page sections, then fixed 500 characters with 50 overlap.
- **Retrieval**: dense only. Top 40, cosine floor 0.18, relative gate 0.22.
- **Reranking**: hand-written (cosine, keyword overlap, type boost) in
  `chat.controller.ts`. `src/lib/reranker.ts` is not imported anywhere.
- **Knowledge graph**: no. **Eval**: no (`scripts/bench-rag.ts` times latency).
- **Weakness**: migration `20260513133718_fix_the_edge_cases` drops the HNSW index and
  no later migration recreates it. Whether a live database has the index: not checked.

### RAG-scrapper-bot
- **Stack**: Next.js API routes, MongoDB for chat history, `gpt-4o-mini` for answers.
- **Vector DB**: Pinecone, one namespace per bot.
- **Embeddings**: `gemini-embedding-2-preview`, 1024 dims, including image embeddings.
- **Chunking**: fixed 500 characters with 50 overlap. Uploaded documents use
  `RecursiveCharacterTextSplitter`, 800 with 100 overlap.
- **Retrieval**: dense only. `/api/chat` takes the top 5. `/api/chat-all` takes 8 or 10
  by question complexity, plus extra queries for uploaded images, with relevance
  floors of 0.45 and 0.3.
- **Reranking**: hand-written in `/api/chat-all` (0.72 cosine, 0.22 keyword overlap,
  type boost), keeping 3 or 4. None in `/api/chat`.
- **Knowledge graph**: no. **Eval**: none found.
- **Weakness**: retrieval logic is copied across routes and differs between them, and
  nothing measures which version is right.

### Ranked, and what RagPilot could copy
Ranked by retrieval design as read from the code. Neither app has an eval, so this is
not a measured ranking.

1. **chatbase-clone**: nothing left to copy. RagPilot already has its ranking gates,
   content-hash upsert, batched embeddings and the same chunk size, and its first
   migration recreates the dropped HNSW index.
2. **RAG-scrapper-bot**: image-aware ingestion (embedding or describing images), which
   RagPilot skips. Worth it only if a customer needs answers about images. Its context
   size that grows with question complexity is an idea to try, but only behind the eval.

## Open items
- [ ] Add eval questions that depend on exact terms (product names, codes, numbers),
      where dense search is likely to miss, then rerun `--hybrid`
      (`backend/evals/decryptedlabs.json`).
- [ ] Read the context for `a12`, `a19`, `a22` and `a30` to see whether the right chunk
      was there. If it was, the problem is generation, and a reranker would not help.

## State left behind
- Docker Desktop and the `ragpilot-dev-db-1` container are running.
- Git worktree `../ragpilot-hybrid` holds this branch, with a copy of `backend/.env`.
- Nothing deployed. Production does not have the `contentTsv` column.
