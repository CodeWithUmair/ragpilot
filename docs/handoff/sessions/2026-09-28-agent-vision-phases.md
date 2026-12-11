# Session: 2026-09-28 Agent vision phases 1-3b

- **Track**: T2 Sales agent
- **Branch / commits**: `a2be9a4`, `d38cace`
- **Confidence**: summarised from `docs/HANDOFF.md` session log

## What changed
- Lead tiering COLD/WARM/HOT (heuristic, no extra LLM cost), D17.
- Owner-authored proactive opener, D18.
- Slack, Discord and Telegram lead forwarding.
- Checkout-link prompt guardrail.
- Clickable source cards and quick-reply chips in the widget (reuses the existing `sources` SSE event).
- Phase 3c (real tool-calling) deliberately paused until an LLM call-log table exists.

## What broke or surprised me
First real OpenAI run found: `OPENAI_BASE_URL=` (empty) became `""`, and
`AsyncOpenAI(base_url="")` is not the same as unset, so every call failed with
`APIConnectionError`. Fixed in `core/config.py` (blank means `None`) with a regression test.

## Open items
- [ ] LLM call log table (tokens, latency, cost) before any tool-calling work.
