---
title: 'Story 4.6: Se og slette lagrede data'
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

**Problem:** Students must see everything stored about them and delete an analysis, a saved CV or the whole account, irreversibly (FR-22, FR-23, SM-6).

**Approach:** `GET /api/mine-data`, `DELETE /api/analyser/{id}`, `DELETE /api/cver/{id}`, `DELETE /api/konto`; Mine data page with confirmation dialogs.

## Boundaries & Constraints

**Always:**
- `GET /api/mine-data` → `{konto: {epost, samtykke_tid, opprettet}, cver: [{id, sprak, opprettet, utdrag}], analyser: [{id, navn, score, sprak, opprettet, lagret_cv_id}]}` with counts equal to the account's DB rows (`utdrag` = first 80 chars of the CV).
- Deletes are explicit per table in one transaction: analysis → its row; saved CV → the CV and analyses using it; account → all analyses, CVs and the account; then the cookie is cleared; an old token then gives `IKKE_INNLOGGET` (the auth dependency checks the account exists). Foreign/missing ids → `IKKE_FUNNET`. 204 on success.
- Frontend: Mine data in the top bar and tab bar (logged in: Analyse, Historikk, Mine data). `/mine-data` (redirect when logged out): `h1` «Mine data», sections «Lagrede CV-er», «Lagrede analyser», «Konto»; delete buttons open a modal confirmation dialog (focus on «Avbryt», focus trap, Esc = Avbryt, focus returns) with EXPERIENCE texts: analysis «Slette analysen «{navn}»? Det kan ikke angres.» («Slett»/«Avbryt»), CV «Slette CV-en og analysene som bruker den? Det kan ikke angres.», account «Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.» («Slett alt»/«Avbryt»). After account deletion: logged-out state, navigate to `/`. «Fant ikke dette.» for IKKE_FUNNET. Deleting the analysis that is open in the session clears `analyse_id`.

**Never:** Soft delete; leftover rows.

</intent-contract>

## Code Map

- `adapters/lagring/repo.py`, `services/{historikk,konto}.py`, `api/{analyser,cver,konto}.py`, `frontend/components/{TopBar,Fanelinje}.tsx`.

## Tasks & Acceptance

**Execution:**
- Backend: routes + repo deletes + tests (counts equal DB rows; CV delete cascades; account delete leaves zero rows for that account and old token → IKKE_INNLOGGET).
- Frontend: `app/mine-data/page.tsx`, `components/BekreftDialog.tsx`, e2e (delete analysis, delete account flow, Esc cancels).

**Acceptance Criteria:**
- Given an account with data, when it is deleted, then no rows reference it and its old cookie gets `IKKE_INNLOGGET`.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.
