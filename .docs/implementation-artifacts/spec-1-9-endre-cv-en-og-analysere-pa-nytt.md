---
title: 'Story 1.9: Endre CV-en og analysere på nytt'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '28496ddfd58fb1423cb98bcfabae5255837cbb5c'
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

**Problem:** After an analysis the student wants to change the CV and see how the score changes against the same keywords, so the change is attributable to the CV alone (FR-10); in demo mode this must work for a test pair too (FR-26).

**Approach:** Add «Endre CV og analyser på nytt» on the result page, an edit form on Analyse (CV prefilled, ad kept), re-analysis that sends `nokkelord`, `nokkelord_token` and `forrige_cv`, and result-page state cards showing keyword reuse and the score change from `endring`.

## Boundaries & Constraints

**Always:**
- Result page: primary button «Endre CV og analyser på nytt» (one primary per screen) navigates client-side to `/?endre=1`.
- Analyse `/` with `endre=1` and a session result shows the edit form (h1 «Analyse»): `text-area` «CV» prefilled with the session CV, `text-area` «Stillingsannonse» prefilled with the session ad and its character counter «n / 15 000», both labelled, primary «Analyser». In demo mode also a secondary link «Velg et annet testpar» back to the demo cards (`/`), and the help text «I demomodus kan du bare analysere testparene. Velg et av dem.» is not shown unless the API returns `BARE_TESTPAR`. Without a session result, `/?endre=1` shows the normal Analyse screen.
- Editing dispatches `cv_endret` / `annonse_endret` (AD-9) on change; `annonse_endret` clears the token, so a changed ad fetches new keywords.
- Submit posts `{cv, annonse, nokkelord, nokkelord_token, forrige_cv}` where `nokkelord` is the list of keyword texts in `indeks` order from the previous result, `nokkelord_token` from the session (omitted if cleared), and `forrige_cv` = the CV of the previous result. Same progress card, double-submit guard and error card as story 1.7; inputs are always kept on error.
- After success: `analyse_fullfort` and navigate to `/resultat`. Result page shows, above the score, a state card:
  - if `nokkelord_gjenbrukt`: «Samme nøkkelord som sist»; else «Nye nøkkelord fra annonsen» (only when this was a re-analysis).
  - if `endring` present: «Forrige analyse 58 → Ny analyse 65, ↑ 7 poeng» (↓ for decrease, «Ingen endring i score» for 0), using only `endring.forrige_score`/`ny_score` for the numbers (the difference is a display subtraction of two given integers), and a list of changed keywords «budsjettering: Ikke funnet → Treff» from `endring.endrede` (texts via `indeks`).
- Empty CV submit → field error under «CV» with the `TOM_TEKST` cv text, `aria-describedby`, focus to the field; no request.

**Never:** No client-side classification or diffing of keywords (only render `endring`). No browser storage. No `testpar_id`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Open edit | result of Økonomi → click «Endre CV og analyser på nytt» | `/?endre=1` with CV and ad prefilled | none |
| Improve CV | append line «- Budsjettering og fakturering i linjeforeningen» and submit | request has nokkelord+token+forrige_cv; result shows «Samme nøkkelord som sist», «Forrige analyse 58 → Ny analyse 66, ↑ 8 poeng» (or whatever `endring` says) and changed keywords listed | none |
| Change ad in demo | edit ad text and submit | token not sent; API returns `BARE_TESTPAR`; error card with that text; inputs kept | error card |
| Empty CV | clear CV, submit | field error, focus to CV, no request | client validation of emptiness only |
| Reload | reload `/?endre=1` | normal Analyse (demo cards), no error | none |

</intent-contract>

## Code Map

- `frontend/app/page.tsx`, `frontend/components/DemoSkjerm.tsx` -- Analyse screen from 1.7.
- `frontend/app/resultat/page.tsx` -- result page from 1.8.
- `frontend/lib/{AnalyseKontekst.tsx,api.ts,meldinger.ts}` -- session, API client, messages.
- `frontend/components/{FremdriftKort,FeilKort,TilstandsKort}.tsx` -- reuse.
- Backend `/api/analyse` already supports `nokkelord`, `nokkelord_token`, `forrige_cv`, `endring` (story 1.6).

## Tasks & Acceptance

**Execution:**
- `frontend/components/{EndreSkjema,TekstFelt,EndringKort}.tsx`.
- `frontend/app/page.tsx`, `frontend/app/resultat/page.tsx`.
- `frontend/lib/endring.ts` -- pure formatting of the delta text from two given integers + changed list (unit-tested).
- `frontend/e2e/endre.spec.ts` -- matrix rows (assert request body via `page.waitForRequest`).

**Acceptance Criteria:**
- Given a test pair result, when the CV is improved and re-analysed, then the API is called with the previous keywords and token and the page shows the delta card with numbers from `endring`.

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 27 findings — high 0, medium 4, low 18, false 2, maybe-false 3
- findings:
  - `[low]` `[patch]` Edge: old API error card returns after field edits — API error cleared on field change.
  - `[low]` `[reject]` Edge: `?endre=1` without result flashes edit form before navigation — transient, harmless.
  - `[medium]` `[patch]` Edge: stale keywords sent after ad change — `nokkelord` only with token.
  - `[low]` `[reject]` Edge: restoring the original ad does not restore the token — extra call only in normal mode; rare.
  - `[low]` `[patch]` Edge: counter above 15 000 without warning — error styling.
  - `[low]` `[patch]` Edge: unknown fra/til crashes endring formatting — skipped.
  - `[low]` `[patch]` Edge: «Samme nøkkelord» without endring — rendered only with endring.
  - `[low]` `[reject]` Edge: wrong lang on edited ad — low.
  - `[low]` `[reject]` Edge: «Velg et annet testpar» while running aborts silently — user-initiated navigation.
  - `[medium]` `[patch]` Blind: delta compares old CV against new keywords after ad change — `forrige_cv` only with token.
  - `[medium]` `[patch]` Blind: stale keywords — same as Edge.
  - `[low]` `[patch]` Blind: «Prøv igjen» for BARE_TESTPAR — action «Velg et annet testpar».
  - `[medium]` `[patch]` Blind: field errors from the server only in the top card — shown under the field.
  - `[low]` `[patch]` Blind: counter — same as Edge.
  - `[low]` `[reject]` Blind: no way back to result in normal mode — browser back works; normal-mode form arrives in 2.3.
  - `[low]` `[patch]` Blind: stale API error — same as Edge.
  - `[low]` `[patch]` Blind: both-empty summary untested — e2e added.
  - `[low]` `[reject]` Blind: delta direction only as arrow text — arrow plus «poeng» wording is clear.
  - `[low]` `[patch]` Blind: «Samme nøkkelord» without delta — same as Edge.
  - `[low]` `[patch]` Blind: missing tests for ad-change path — e2e added.
  - `[low]` `[reject]` Blind: fragile test selectors — pass reliably.
  - `[false]` `[reject]` Blind: draft lost on reload — FR-10/AD-9 forbid browser storage.
  - `[low]` `[patch]` VerifGap: «Nye nøkkelord fra annonsen» branch untested — routed e2e.
  - `[low]` `[patch]` VerifGap: empty ad / both empty untested — e2e.
  - `[maybe-false]` `[patch]` Intent: keyword reuse not stated on the Analyse screen — status line on the edit form.
  - `[maybe-false]` `[reject]` Intent: ad editable in demo (AC1 «beholdt») — needed for AC3; demo rejects edited ads with BARE_TESTPAR.
  - `[maybe-false]` `[reject]` Intent: AC3 user-visible part only reachable in normal mode — covered by routed e2e.
  - `[false]` `[reject]` Intent: delta numbers literal — numbers from `endring`, as required.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of the edit form and the result with delta card at 390 px and 1280 px, light and dark.

## Auto Run Result

Status: done

**Summary:** «Endre CV og analyser på nytt» on Resultat → edit form on `/?endre=1` (CV + ad prefilled, counter, status line about keyword reuse), re-analysis sending `nokkelord`+`nokkelord_token`+`forrige_cv` only while the ad is unchanged, result state card «Samme nøkkelord som sist» with delta from `endring` and changed keywords, «Nye nøkkelord fra annonsen» after an ad change, field-level server errors, BARE_TESTPAR card with «Velg et annet testpar».

**Review:** 27 findings; patches listed in the triage log (4 medium). Rest rejected.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots 390/1280 light/dark inspected.
