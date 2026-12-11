# Session: 2026-09-27 Port to FastAPI and LangGraph

- **Track**: T1 Core platform
- **Branch / commits**: `808378f`, `4135aa5`
- **Confidence**: summarised from `docs/HANDOFF.md` and `docs/HISTORY.md`

## What changed
- Found and removed malware in the original Express repo; created `ragpilot` from the cleaned commit.
- Rewrote the backend in FastAPI with a LangGraph agent, Better-Auth-compatible auth,
  idempotent Alembic migration, SSRF guard, tenant-isolation fixes.
- 204 tests at that point (236 by 2026-09-29), Docker, nginx, CI, DO spec, frontend rebrand.
- Added the `CLAUDE.md` and `docs/` project memory.

## Where the detail lives
`docs/HISTORY.md` (origin, malware incident) and `docs/DECISIONS.md` (why things are the way they are).
