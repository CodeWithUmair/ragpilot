# Prompt for Claude Code in VS Code on the laptop

Use this when the cloud session cannot reach OpenAI, the eval site, or your other
repos. Run it on the laptop, where `backend/.env` has the real OpenAI key.

## Before you paste it (permissions)

1. Open the `ragpilot` folder in VS Code and start Claude Code there.
2. Give it read access to the folder that holds your other projects, either way:
   - start it with `claude --add-dir "C:\Users\Ali\Desktop\Umair"` (change the path to your projects root), or
   - type `/add-dir C:\Users\Ali\Desktop\Umair` inside the session.
3. Allow read-only tools for that folder (Read, Glob, Grep). Do NOT allow edits there.
4. Docker Desktop must be running (the eval needs Postgres with pgvector on :5433).

## The prompt

```
You are working in the ragpilot repo. Read CLAUDE.md, docs/handoff/README.md and
docs/handoff/sessions/2026-12-11-handoff-system-and-rag-audit.md first.

Branch: claude/hopeful-bohr-pigdra. It adds hybrid search (pgvector + Postgres
full-text with Reciprocal Rank Fusion), behind a flag that is OFF by default.
Pull it: git fetch origin claude/hopeful-bohr-pigdra && git checkout claude/hopeful-bohr-pigdra

## Part 1: run the eval, baseline vs hybrid

1. docker compose -f docker-compose.dev.yml up -d   (Postgres is on port 5433, see docs/HANDOFF.md)
2. cd backend && uv sync
3. Make sure backend/.env has DATABASE_URL on :5433 and a real OPENAI_API_KEY. Do not print the key.
4. uv run alembic upgrade head      (new migration 0005_content_tsv adds the "contentTsv" column and GIN index)
5. uv run ruff check . && uv run pytest -q     (must be green)
6. uv run python -m evals.run_eval --ingest     (crawl and index once; this is the baseline run, dense only)
7. uv run python -m evals.run_eval              (baseline again, to see run-to-run noise)
8. uv run python -m evals.run_eval --hybrid     (hybrid run)
9. uv run python -m evals.run_eval --hybrid     (hybrid again)

Compare the "summary" of the saved files in backend/evals/runs/. Report a table with:
accuracy, fully_correct, retrieval_hit_rate, citation_hit_rate, hallucination_rate,
ttft_p50_s, ttft_p95_s, cost_per_100_usd, and by_kind accuracy. Then list every
question whose verdict changed between baseline and hybrid, with the question text and
both verdicts. Say plainly if the difference is inside the baseline run-to-run noise.
Previous baseline (2026-11-19): accuracy 0.917, retrieval hit 1.0, citation hit 0.833, hallucination 0.0.

Decision rule: only recommend turning HYBRID_SEARCH on in production if hybrid is better
than the noise range on accuracy or citation hit AND hallucination does not rise. If it
is not better, say so and recommend leaving it off. Do not tune any constant in
backend/app/rag/retrieval.py to make the numbers look better (CLAUDE.md rule 7).

## Part 2: audit my other RAG apps (READ ONLY)

Search under the extra directory I added (my projects root) for other RAG apps. Look for
signals: pgvector, pinecone, qdrant, weaviate, chroma, lancedb, faiss, milvus, embeddings,
langchain, llamaindex, langgraph, rerank, cohere, bge, cross-encoder, bm25, tsvector,
neo4j, graph rag, hybrid.

Hard rules for this part:
- Read only. Do not edit, install, build, run, or `git checkout` anything in those repos.
- Never open or print .env files, keys, tokens or credentials. Skip them.
- Do not run any script, task or package script from those repos. Do not trust or execute
  .vscode/tasks.json, postinstall scripts, or odd font or "init" files. This machine has
  had malware in git history before. The old clone chatbase-clone has it in commit 6144e0e:
  never check out old commits there.
- Skip node_modules, .venv, dist, build, .next, and .git internals.

For each RAG app found, report: path, language and framework, vector DB or index,
embedding model and dimensions, chunking (size and overlap), retrieval method (dense only,
hybrid, keyword), reranking (none, hand-written scoring, cross-encoder or hosted API, and
which), knowledge graph (yes or no), whether it has an eval, and one weakness.

Write the result to docs/handoff/sessions/<today>-laptop-rag-audit.md in ragpilot using
docs/handoff/TEMPLATE.md. End with a ranked list: which app's retrieval is best, and what
ragpilot could copy from each. Use only facts you read in the code. If you did not check
something, write "not checked". No em dashes or en dashes.

## Finish

Update docs/handoff/README.md (session index and the T6 row) and docs/HANDOFF.md if
production state changed. Commit on this branch with the Co-Authored-By trailer and push.
Do not open a pull request and do not deploy.
```

## Notes

- To go live after a good result: set `HYBRID_SEARCH=true` in the droplet's `backend/.env`,
  run `alembic upgrade head` there first, then `pm2 restart ragpilot-api`.
- Migration 0005 rewrites the `KnowledgeVector` table once (stored generated column). It is
  small today, so this is quick, but run it outside peak traffic.
