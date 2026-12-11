# Handoff system

One folder, one file per working session, grouped by **track** (a long-running
thread of work). A new chat reads this index first, then only the track files it
needs. `docs/HANDOFF.md` stays the one-page "current state of production"; this
folder is the history and the live work queue.

## How to use it (every session)

1. **Start**: read `docs/HANDOFF.md` (state), then the **Tracks** table below.
   Open the newest session file of the track you are continuing.
2. **During**: note decisions and surprises as you go (what broke, what you measured, what you decided).
3. **End**: copy `TEMPLATE.md` to `sessions/YYYY-MM-DD-<slug>.md`, fill it, then:
   - add one row to **Session index** (newest on top),
   - update the track's **Status** and **Next** in the Tracks table,
   - if production state changed, update `docs/HANDOFF.md` too.
4. Write real facts only: URLs, commit hashes, numbers you measured. If you did
   not measure it, write "not measured".

## Tracks

| ID | Track | Status | Next action | Last session |
|---|---|---|---|---|
| T1 | Core platform (FastAPI port, LangGraph agent, auth, ingestion) | Done | none | 2026-09-27 |
| T2 | Sales agent (lead tiering, opener, forwarding, source cards) | Phases 1-3b done, 3c paused | LLM call log table, then decide 3c | 2026-09-28 |
| T3 | Deployment and infra (Vercel, droplet, Neon, DNS, OAuth) | Live | demo chatbot token on landing page; move off shared droplet when traffic justifies | 2026-09-29 |
| T4 | Plans, limits and billing (Free/Pro, Lemon Squeezy) | Live, partly verified | monthly message-usage reset job | 2026-10-02 |
| T5 | Security and supply chain (malware history, SSRF, rate limits) | Open watch item | keep checking for forged commits | 2026-11-16 |
| T6 | Retrieval quality and evals | Hybrid measured: gain inside noise, `HYBRID_SEARCH` stays off | add exact-term eval questions, check whether the partial answers had the right chunk; real reranker only if eval says retrieval is the bottleneck | 2026-12-11 |

## Session index (newest first)

| Date | Track | File | One line |
|---|---|---|---|
| 2026-12-11 | T6 | [sessions/2026-12-11-laptop-rag-audit.md](sessions/2026-12-11-laptop-rag-audit.md) | Hybrid eval run (inside noise, stays off); audited two other RAG apps |
| 2026-12-11 | T6 | [sessions/2026-12-11-handoff-system-and-rag-audit.md](sessions/2026-12-11-handoff-system-and-rag-audit.md) | Created this handoff system; audited re-ranking; added hybrid search (tsvector + RRF), eval not yet run |
| 2026-11-19 | T6 | [sessions/2026-11-19-eval-script.md](sessions/2026-11-19-eval-script.md) | Answer-quality eval; accuracy 0.798 to 0.917 across 4 runs |
| 2026-11-16 | T5 | [sessions/2026-11-16-malware-removal.md](sessions/2026-11-16-malware-removal.md) | Forged branch tip with malware payload reverted |
| 2026-10-01 | T4 | [sessions/2026-10-01-plans-and-billing.md](sessions/2026-10-01-plans-and-billing.md) | Per-plan limits, Pro gating, Lemon Squeezy billing (backfilled from git) |
| 2026-09-29 | T3 | [sessions/2026-09-29-deployment-day.md](sessions/2026-09-29-deployment-day.md) | Went live; full detail in docs/HANDOFF.md session log |
| 2026-09-28 | T2 | [sessions/2026-09-28-agent-vision-phases.md](sessions/2026-09-28-agent-vision-phases.md) | Agent vision phases 1-3b; first real OpenAI smoke test |
| 2026-09-27 | T1 | [sessions/2026-09-27-port-to-fastapi.md](sessions/2026-09-27-port-to-fastapi.md) | Express to FastAPI + LangGraph rebuild |

Sessions marked "backfilled" were reconstructed from git history and
`docs/HANDOFF.md` on 2026-12-11, not written by the person present at the time.
Treat their detail as lower confidence than same-day entries.

## Rules

- Never put secrets in these files. Say where a secret lives, not what it is.
- No em dashes or en dashes in anything user-facing. Keep the same habit here.
- One session file per session. Do not edit old ones except to fix a fact; add a correction line instead.
