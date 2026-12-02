---
title: 'Story 1.7: Velge testpar og se fremdrift'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '8c8370bbe65c4207f49f77d35eafe4c2ca9e51de'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/key-analyse-inndata.html'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** In demo mode a sensor must be able to pick one of five test pairs on the Analyse screen, see that the analysis is working, and land on the result — with the session held only in browser memory.

**Approach:** Add `AnalyseKontekst` (one `useReducer` with named actions) in the root layout, a Demo screen with five test-pair cards on `/`, an API client using the generated types, a timed progress card, error state card, and a minimal `/resultat` route with heading and score (story 1.8 completes it).

## Boundaries & Constraints

**Always:**
- `frontend/lib/AnalyseKontekst.tsx`: state `{annonse, cv, resultat, nokkelord_token, trinn2, ki_info_vist, analyse_id, forrige?}` changed only through one `useReducer` with the named actions `analyse_fullfort`, `cv_endret`, `annonse_endret`, `trinn2_fullfort`, `ki_info_bekreftet`, `lagret`, `nullstill` (AD-9); `cv_endret`/`annonse_endret` clear `trinn2` and `analyse_id`; `annonse_endret` also clears `nokkelord_token`. Export the pure reducer and unit-test it. Nothing from the session is written to `localStorage`, `sessionStorage`, cookies or IndexedDB.
- `frontend/lib/api.ts`: `postAnalyse(body)` and `hentTestpar()` with relative `/api/...` paths, typed only with `frontend/lib/api-typer.ts` (generated; never hand-write API types). Any response outside the error contract becomes `INTERN_FEIL` via `tolkFeilsvar` in `meldinger.ts`.
- Mode comes only from `GET /api/status` (`lib/status.ts`). In demo mode `/` shows the Demo screen: `h1` «Analyse», five cards from `GET /api/demo/testpar` showing fagfelt, stillingstittel and language («Norsk»/«Engelsk»), in id order, each a real button (keyboard operable, ≥44 px). Non-demo mode shows a short placeholder (input fields arrive in story 2.3).
- Choosing a card posts the pair's `cv` and `annonse` to `/api/analyse` exactly as normal mode would (no `testpar_id`). While running: the progress card (`state-card`) lists «Leser CV-en», «Henter nøkkelord fra annonsen» with the dashed «✦ KI» pill, «Regner ut score» with the solid «Kode» pill, advanced on a frontend timer (no status route); the trigger shows «Analyserer…», is `aria-disabled`/guarded against double submit. In demo mode no wait-time hint; in normal mode the hint «Det kan ta opptil 15 sekunder.» is shown.
- On success: dispatch `analyse_fullfort` (stores texts, result, token) and navigate client-side to `/resultat`; the result page shows `h1` «Slik treffer CV-en din annonsen» and the score as a number «58 av 100»; focus moves to the `h1` and an `aria-live="polite"` region announces it (reuse `FokusVedSidebytte`). Add an e2e test proving focus lands on the new `h1` (closes the deferral from 1.2).
- `/resultat` without a result in the session (e.g. after reload) redirects/replaces to `/` silently — no error message (FR-10).
- On API error: `state-card-error` with ✕, the text from `meldinger.ts` for the code, and one action «Prøv igjen» that re-sends the same request; the chosen pair stays selected.
- Visual design from DESIGN.md tokens and the mockup; no component library.

**Never:** No business logic in the frontend (no scoring, no text searching). No server components fetching the API. No browser storage for the session.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Demo screen | demo mode, `/` | 5 cards with fagfelt, stillingstittel, språk | none |
| Pick pair | click «Økonomi» card | progress card, then `/resultat` with «Slik treffer CV-en din annonsen» and «58 av 100», focus on h1 | none |
| Double click | click twice quickly | exactly one POST | guard |
| API error | `/api/analyse` routed to 422 `BARE_TESTPAR` | error card with the BARE_TESTPAR text and «Prøv igjen» | retry re-posts |
| Garbage response | routed to 500 HTML | error card with INTERN_FEIL text | `tolkFeilsvar` |
| Reload on result | reload `/resultat` | Analyse screen, no error | redirect |
| Reducer | `annonse_endret` after `analyse_fullfort` | token, trinn2, analyse_id cleared | unit test |

</intent-contract>

## Code Map

- `frontend/app/layout.tsx` -- root layout; wrap children in the context provider.
- `frontend/app/page.tsx` -- Analyse placeholder to replace.
- `frontend/components/FokusVedSidebytte.tsx` -- focus-to-h1 on navigation.
- `frontend/lib/{status,meldinger,api-typer}.ts` -- status fetch, messages, generated types.
- `frontend/e2e/*.spec.ts`, `playwright.config.ts` -- harness runs in demo mode.
- `backend` -- `/api/demo/testpar` and `/api/analyse` exist (stories 1.5, 1.6).

## Tasks & Acceptance

**Execution:**
- `frontend/lib/AnalyseKontekst.tsx` (+ `analyseReducer.test.ts`).
- `frontend/lib/api.ts` (+ unit test for error mapping with mocked fetch).
- `frontend/components/{DemoSkjerm,TestparKort,FremdriftKort,FeilKort,KiPille,KodePille}.tsx`.
- `frontend/app/page.tsx`, `frontend/app/resultat/page.tsx`, `frontend/app/layout.tsx`.
- `frontend/e2e/demoflyt.spec.ts` -- matrix rows (use `page.route` for error rows).

**Acceptance Criteria:**
- Given demo mode, when a sensor picks each of the five pairs in turn (returning to `/` between), then each reaches `/resultat` with a score.
- Given the app, when inspected after an analysis, then `localStorage` holds at most the theme key and `sessionStorage` is empty.

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 27 findings — high 0, medium 3, low 19, false 2, maybe-false 3
- findings:
  - `[low]` `[reject]` Blind: redirect from `/resultat` announces «Analyse» — announcing the landing page is correct; FR-10 only forbids an error message.
  - `[maybe-false]` `[reject]` Blind: heading announced twice (focus + live region) — spec asked for both; low if true.
  - `[low]` `[patch]` Blind: focus lost after «Prøv igjen» — focus moved to the selected card.
  - `[low]` `[patch]` Blind: progress card re-announces fully per step — single live element for the current step.
  - `[medium]` `[patch]` Blind: status failure silently treated as normal mode, nothing while loading — error state with retry + loading text.
  - `[low]` `[patch]` Blind: requests never cancelled — abort on unmount + 95 s timeout.
  - `[low]` `[patch]` Blind: response shape check too shallow — more fields required.
  - `[low]` `[patch]` Blind: e2e `kall[0]` race — `expect.poll`.
  - `[low]` `[patch]` Blind: `forrige` missing from STARTTILSTAND — `null` + `toStrictEqual`.
  - `[low]` `[reject]` Blind: missing hook/axe unit tests — covered through e2e.
  - `[low]` `[reject]` Blind: e2e assumes demo mode — Playwright config forces DEMO_MODE=true.
  - `[low]` `[patch]` Blind: locale-dependent sort — plain comparison.
  - `[medium]` `[patch]` Edge: status failure → normal mode — same as Blind.
  - `[low]` `[patch]` Edge: empty test-pair list renders nothing — INTERN_FEIL with retry.
  - `[false]` `[reject]` Edge: duplicate ids — ids are folder names, unique by construction.
  - `[low]` `[patch]` Edge: request never answers — timeout.
  - `[low]` `[patch]` Edge: guard not released if navigation fails — reset in finally.
  - `[low]` `[patch]` Edge: stillingstittel/sprak unchecked — same as shape check.
  - `[maybe-false]` `[reject]` Edge: same heading text not re-announced — consecutive identical headings do not occur between routes.
  - `[false]` `[reject]` Edge: IKKE_FUNNET retry loop after mode change — mode cannot change without restart.
  - `[low]` `[patch]` Edge: card order compared to raw API order — compared to sorted list.
  - `[medium]` `[patch]` VerifGap: normal-mode placeholder / failed status untested — e2e added.
  - `[low]` `[patch]` VerifGap: `/resultat` aria-current and «Resultat» untested — e2e added.
  - `[low]` `[patch]` VerifGap: progress steps advancing untested — e2e added.
  - `[low]` `[patch]` VerifGap: test-pair load error + retry untested — e2e added.
  - `[low]` `[reject]` VerifGap other: normal-mode hint unreachable — arrives with story 2.3.
  - `[maybe-false]` `[reject]` Intent: card click both selects and starts (no separate «Analyser» button) — story 1.7 AC accepts it; UX-DR11 cards replace the inputs.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of `/` (demo screen), progress state and `/resultat` at 390 px and 1280 px, light and dark; compare with mockup.

## Auto Run Result

Status: done

**Summary:** `AnalyseKontekst` (one reducer, named actions, memory only), API client with generated types, Demo screen with five test-pair cards, timed progress card with KI/Kode pills, error card with retry, status error/loading states, minimal `/resultat` (heading, title, score) with silent redirect when no session, focus + live announcement on navigation.

**Review:** 27 findings; patches: status error state, retry focus, single live progress text, abort/timeout, stricter response check, `forrige` null, plain id sort, empty list handling, e2e race fix, plus e2e tests for normal-mode placeholder, progress steps, list-load retry and `/resultat` nav state. Rest rejected.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots 390/1280 light/dark inspected.
