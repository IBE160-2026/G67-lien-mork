---
title: 'Story 4.4: Historikk og gjenbruk av lagret CV'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '4f6081da2a6fb64275308cc55eec24fad8f5cad1'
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

**Problem:** A logged-in student needs to see saved analyses, reopen one exactly as saved, and analyse a saved CV against a new ad (FR-20).

**Approach:** `GET /api/analyser` (list), `GET /api/analyser/{id}` (snapshot), `GET /api/cver` and `GET /api/cver/{id}`; Historikk page with rows and actions; «Åpne» shows the stored snapshot on the result page; «Analyser lagret CV mot ny annonse» fills the CV field.

## Boundaries & Constraints

**Always:**
- List returns `[{id, navn, score, sprak, opprettet, lagret_cv_id}]` newest first (decrypting navn/score). Snapshot returns `{id, navn, sprak, opprettet, resultat: AnalyseResultat, trinn2: ForbedreSvar | null, lagret_cv_id}`. CV endpoints return `{id, sprak, opprettet, cv}` (single) / list without text. Foreign or missing id → `IKKE_FUNNET`.
- Frontend: Historikk in the top bar (≥700 px, logged in) and the tab bar (logged in: Analyse, Historikk). `/historikk` (redirect to `/logg-inn?neste=/historikk` when logged out): `h1` «Historikk», rows with local date, name, score and actions «Åpne» and «Analyser lagret CV mot ny annonse»; empty state «Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»» with link to Analyse; `lang="en"` on names/content when `sprak == "en"`.
- «Åpne»: fetch the snapshot, dispatch `analyse_fullfort` with the stored result (and texts: cv from `GET /api/cver/{lagret_cv_id}`, annonse from the result), `trinn2_fullfort` if present, `lagret` with the id, then navigate to `/resultat`; the page shows the snapshot unchanged (no recomputation).
- «Analyser lagret CV mot ny annonse»: fetch the CV text, dispatch `cv_endret` with it and `annonse_endret` with "", navigate to `/` (normal mode form or edit form) with the CV prefilled; trinn 1 never sends `lagret_cv_id`.
- In demo mode the demo form shows test pairs; for this flow in demo mode route to the edit form `/?endre=1` only if a result exists — otherwise show the CV in the normal form is not available in demo; acceptable: in demo mode the action navigates to `/` and shows the test pairs with a note «I demomodus kan du bare analysere testparene.» (document choice).

**Never:** Recompute snapshots on open; send `lagret_cv_id` in trinn 1.

</intent-contract>

## Code Map

- `services/historikk.py`, `adapters/lagring/repo.py`, `api/analyser.py` (4.3); `frontend/lib/{AnalyseKontekst.tsx,konto.ts,api.ts}`, `components/{TopBar,Fanelinje}.tsx`.

## Tasks & Acceptance

**Execution:**
- Backend: list/get routes + `api/cver.py`, tests incl. ownership.
- Frontend: `app/historikk/page.tsx`, `components/HistorikkRad.tsx`, nav links, e2e (save two analyses, list shows both newest first, «Åpne» shows same score, empty state).

**Acceptance Criteria:**
- Given a saved analysis, when «Åpne» is used, then `/resultat` shows the stored score and keywords exactly.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 33 findings — high 0, medium 4, low 19, false 2, maybe-false 8
- findings:
  - `[medium]` `[patch]` VerifGap: trinn2 restore on «Åpne» untested — e2e.
  - `[low]` `[patch]` VerifGap: page error handling untested — routed e2e.
  - `[low]` `[patch]` VerifGap: /api/cver order untested — test.
  - `[medium]` `[patch]` Blind: «Åpne» keeps an unrelated `forrige` — `nullstill` first.
  - `[low]` `[patch]` Blind: «Åpne» needlessly fetches the CV — uses `resultat.cv`.
  - `[low]` `[reject]` Blind: `GET /api/cver` unused by frontend — part of the spine route table; used by Mine data (4.6).
  - `[low]` `[patch]` Blind: list routes document impossible 404 — own error set.
  - `[medium]` `[patch]` Blind: no `Cache-Control: no-store` on personal data — added.
  - `[maybe-false]` `[reject]` Blind / Edge: old snapshots vs schema changes — AD-12: delete app.db on model change; now mapped to INTERN_FEIL.
  - `[low]` `[reject]` Blind: unbounded lists — local app, small data.
  - `[low]` `[patch]` Blind: logged-out e2e incomplete — completed.
  - `[low]` `[patch]` Blind: reducer sequence test — added.
  - `[low]` `[reject]` Blind: list shows created, not changed date — spec says date; low.
  - `[low]` `[reject]` Blind: same-second ordering — low.
  - `[low]` `[patch]` Blind: snapshot with trinn2 service test — added.
  - `[low]` `[reject]` Blind: empty-state full stop — EXPERIENCE text verbatim.
  - `[low]` `[patch]` Blind: `erSprak` duplication — unified.
  - `[low]` `[patch]` Edge: undecryptable row breaks list — skipped and logged by id.
  - `[low]` `[patch]` Edge: snapshot JSON/validation errors — INTERN_FEIL.
  - `[maybe-false]` `[reject]` Edge: old token after prompt version change — PROMPT_VERSJON changes are re-recordings in development; low.
  - `[low]` `[patch]` Edge: empty feil array — INTERN_FEIL fallback.
  - `[low]` `[patch]` Edge: list not reset on account change — reset.
  - `[low]` `[reject]` Edge: reuse waits for status retries — low.
  - `[low]` `[patch]` Edge: reuse keeps an old result — `nullstill` first.
  - `[maybe-false]` `[reject]` Intent: demo mode reuse goes to test pairs — documented spec choice (FR-26 demo only analyses test pairs).
  - `[maybe-false]` `[reject]` Intent: normal-mode reuse only tested with stubbed status — backend is demo in e2e; acceptable.
  - `[maybe-false]` `[reject]` Intent: PUT after «Åpne» overwrites snapshot — AD-19: same session saves update the row.
  - `[maybe-false]` `[reject]` Intent: `lang` from stored `sprak` on student-given name — UX-DR40 via stored sprak per spec.
  - remaining items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.

## Auto Run Result

Status: done

**Summary:** Read routes `GET /api/analyser` (newest first), `GET /api/analyser/{id}` (stored snapshot), `GET /api/cver`, `GET /api/cver/{id}` scoped to the account (`IKKE_FUNNET` otherwise), `Cache-Control: no-store` on personal-data routes; `/historikk` page (rows with date, name, score, «Åpne» and «Analyser lagret CV mot ny annonse», empty state, error handling, logged-out redirect), Historikk in top bar and tab bar; «Åpne» restores the snapshot unchanged (incl. trinn 2) and links a later «Lagre» to the same row; reuse fills the CV field (normal mode) and keeps the saved CV id for the next save; demo mode goes to the test pairs (documented choice).

**Review:** 33 findings; patches listed in the triage log (4 medium).

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots inspected.
