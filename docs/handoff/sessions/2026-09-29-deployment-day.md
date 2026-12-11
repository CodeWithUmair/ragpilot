# Session: 2026-09-29 Deployment day

- **Track**: T3 Deployment and infra (also T2 hardening)
- **Branch / commits**: `6a6bdec`, `d11179f`, `935cd94`, `745e3bf`, `da3a93b` and others
- **Confidence**: full detail already written live in `docs/HANDOFF.md` (Session log, items 1-17)

## Summary
RagPilot went live: Vercel frontend (`rag.umairamir.com`), FastAPI behind nginx on a
shared DigitalOcean droplet (`rag-api.umairamir.com`, pm2 process `ragpilot-api`),
Neon Postgres with pgvector and HNSW. Also shipped per-IP rate limiting, input
length caps, a real landing page, an em-dash filter on streamed chat output, and a
fix for Google OAuth `invalid_client` (rotated secret).

## Where the detail lives
`docs/HANDOFF.md` sections "How it's actually deployed", "Environment facts",
"Known gaps" and the session log. Do not duplicate it here.

## Open items carried forward
- [ ] Public demo chatbot on the landing page (`NEXT_PUBLIC_DEMO_CHATBOT_TOKEN`).
- [ ] Playwright e2e against production backend.
- [ ] Move off the shared droplet when traffic justifies it.
