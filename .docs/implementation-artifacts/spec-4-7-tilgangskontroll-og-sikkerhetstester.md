---
title: 'Story 4.7: Tilgangskontroll og sikkerhetstester'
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

**Problem:** No student may reach another student's data, even with a known id, and the security properties (encryption, hashing, no personal data in logs, Mine data equals DB rows) must be proven automatically (FR-24, SM-7, SM-9).

**Approach:** Cross-account tests for every account-scoped route, an architecture test that every repository function requires `konto_id`, and the SM-9 security test suite; frontend «Fant ikke dette.» state for foreign ids.

## Boundaries & Constraints

**Always:**
- For two accounts A and B: A cannot GET/PUT/DELETE B's analysis or CV by id (all → 404 `IKKE_FUNNET`, identical to a non-existent id), and B's data is unchanged afterwards; `/api/gap`, `/api/mine-data`, lists only show own data.
- Architecture/inspection test: every public function in `adapters/lagring/repo.py` that reads or writes analyses/CVs has a required `konto_id` parameter (inspect signatures), and no function fetches by id alone.
- SM-9 suite: raw SQLite read shows no CV/ad/result sentence and no plaintext name; `passord_hash` starts with a bcrypt prefix and is not the password; analysing and saving a known CV leaves no sentence of it in captured logs; Mine data counts equal DB row counts.
- Frontend: opening `/historikk` or `/resultat` via a foreign/missing id (if any route takes ids client-side) shows «Fant ikke dette.»; e2e for «Åpne» on a routed 404 shows the text.

**Never:** Different responses for «foreign» vs «missing».

</intent-contract>

## Code Map

- `backend/tests/`, `adapters/lagring/repo.py`, all account routes; `frontend/app/historikk/page.tsx`.

## Tasks & Acceptance

**Execution:**
- Backend: `tests/test_tilgang.py`, `tests/test_sikkerhet.py`, signature test; fix any route that leaks.
- Frontend: not-found state + e2e.

**Acceptance Criteria:**
- Given two accounts, when A requests B's analysis by id, then 404 `IKKE_FUNNET` is returned exactly as for a random id.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.
