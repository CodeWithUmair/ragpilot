# Session: 2026-10-01 and 10-02 Plans, limits and billing

- **Track**: T4 Plans, limits and billing
- **Branch / commits**: `101ec62`, `a3c4550`, `1b92bb7`, `4ab5323`, `eaaa59f`, `b256246`, `97ca548` and UI polish up to `020c80a`
- **Confidence**: backfilled from git commit messages only

## What changed (per commit titles)
- Site discovery collapses www and apex duplicates.
- Crawl page cap is a per-plan limit (Free 50, Pro 300).
- Admin can edit per-plan limits (messages, chatbots, crawl pages).
- Lead capture is gated to Pro; the lead form moved into a modal.
- Lemon Squeezy billing added for the Pro plan.
- "Powered by" badge: Pro drops it automatically (the toggle was removed).
- UI fixes: theme toggle, lead modal width and tooltip, settings refetch.

## Not verified
- Whether Lemon Squeezy is live in production, webhook setup, and where its keys live.
  The old roadmap still says "Stripe billing" as a to-do, so `docs/ROADMAP.md` is stale here.

## Open items
- [ ] Document the Lemon Squeezy setup (variant IDs, webhook URL, env var names) in `docs/HANDOFF.md`.
- [ ] Monthly message-usage reset job (known gap, still open).
