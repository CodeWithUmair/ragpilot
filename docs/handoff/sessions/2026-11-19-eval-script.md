# Session: 2026-11-19 Answer-quality eval

- **Track**: T6 Retrieval quality and evals
- **Branch / commits**: `feat/eval-script`, `c66fc89`, `3c8e249`, merged as `5e20742` (PR #1)
- **Confidence**: reconstructed from git and the run files

## Goal
Get real numbers for answer quality instead of guessing.

## What changed
- `backend/evals/run_eval.py` runs the real chat graph over `backend/evals/decryptedlabs.json`
  and scores it: LLM-judge accuracy, hallucination rate, retrieval hit, citation hit,
  latency p50/p95, cost per 100 questions. Runs saved to `backend/evals/runs/<utc>.json`.
- Ingestion now indexes stat counters, `<dl>` facts and meta descriptions (`3c8e249`).
  This was the fix that moved the score between runs.

## What I measured (42 questions, from `evals/runs`)

| Run (UTC) | Accuracy | Fully correct | Retrieval hit | Citation hit | Hallucination | Cost per 100 q |
|---|---|---|---|---|---|---|
| 133727 | 0.798 | 31 | 0.967 | 0.867 | 0.0 | $0.0237 |
| 134923 | 0.881 | 35 | 0.967 | 0.833 | 0.0 | $0.0235 |
| 135254 | 0.917 | 36 | 1.0 | 0.833 | 0.0 | $0.0242 |
| 135516 | 0.917 | 36 | 1.0 | 0.833 | 0.0 | $0.0241 |

Latency in the last run: first token p50 1.31s, p95 1.65s; total p50 1.96s, p95 3.14s.

## Decisions
- Bot tokens only count toward cost; the judge is excluded.

## Open items
- [ ] Look at the 6 not-fully-correct questions in the latest run by category.
- [ ] Citation hit (0.833) is lower than retrieval hit (1.0): the right page reaches
      the model but is not always returned as a source. Check `SOURCE_MIN_SCORE=0.5` in `rag/retrieval.py`.
- [ ] Only one site's question set exists. Add a second before trusting the numbers.

## State left behind
- Test namespace `eval-decryptedlabs` exists in the vector table of whichever DB the eval ran against.
