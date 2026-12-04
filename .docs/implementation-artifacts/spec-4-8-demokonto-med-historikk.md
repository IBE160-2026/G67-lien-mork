---
title: 'Story 4.8: Demokonto med historikk'
type: 'feature'
created: '2026-12-03'
status: 'draft'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-4-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** A sensor must be able to log in to a ready-made demo account with history and recurring gaps without registering (FR-27).

**Approach:** In demo mode recreate `demo.db` at startup and seed `demo@seksti-sju.local` / `demo1234` (constants in `config.py`) with one saved analysis per test pair via the same service path as `POST /api/analyser`; document it in the README.

## Boundaries & Constraints

**Always:**
- `services/historikk.seed_demokonto()` called from `main.py` only in demo mode: registers the account (consent given), and for each test pair runs the analysis with the recorded keywords (demo client) and saves it with `navn = stillingstittel` through the same save function the route uses (token + recompute), including the recorded Foreslå step-2 answer if available. Must produce at least one recurring gap (≥2 analyses in the same language sharing an Ikke funnet keyword) — test it via `tilbakevendende_gap`; if the five pairs do not share one, the seeding adds a second saved analysis of one pair with a lightly edited CV (still via the same path) so a recurring gap exists — document the choice.
- Normal mode: no demo account (test).
- Registration remains possible in demo mode; accounts disappear on restart because `demo.db` is recreated.
- README «Demokonto» section: login `demo@seksti-sju.local` / `demo1234`, what it contains, that registration works in demo mode but accounts vanish on restart.
- e2e: log in with the demo account, Historikk shows ≥5 rows and at least one recurring gap.

**Never:** Demo account in normal mode; separate seeding logic that bypasses the save path.

</intent-contract>

## Code Map

- `backend/app/main.py`, `config.py` (`DEMO_EPOST`, `DEMO_PASSORD`), `services/{historikk,konto,analyse}.py`, `adapters/testsett.py`, `README.md`.

## Tasks & Acceptance

**Execution:**
- Backend: seeding + tests; README; e2e `demokonto.spec.ts`.

**Acceptance Criteria:**
- Given demo mode, when the app starts, then logging in as the demo account shows history and a recurring gap.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.
