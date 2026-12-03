---
title: 'Story 2.3: Lime inn egne tekster'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '0650d5fb17bc25a01e96013e6d2aa00c5a6f15d9'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/implementation-artifacts/epic-2-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/key-analyse-inndata.html'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** In normal mode the Analyse screen is a placeholder; students need to paste their own job ad and CV, get clear field-level errors, and keep what they typed whenever something goes wrong.

**Approach:** Replace the normal-mode placeholder with an input form (ad + CV text areas, counter, help texts, «Analyser»), client-side emptiness checks with field errors and summary, server errors mapped to fields, reuse of the existing analysis hook/progress/error cards, and backend tests for the edge cases in `.docs/testdata/kanttilfeller/`.

## Boundaries & Constraints

**Always:**
- Normal mode `/`: `h1` «Analyse»; `text-area` «Stillingsannonse» with help «Lim inn hele annonsen.» and live counter «N / 15 000 tegn» (counter only displays length; the 15 000 rule is enforced by the backend); `text-area` «CV» with help «Lim inn CV-en som tekst, eller last opp en PDF.» (PDF upload arrives in 2.4 — leave a clear slot, no dead control); primary «Analyser». Labels always visible; reuse the `TekstFelt` component if story 1.9 created one, else create it and let 1.9 reuse it.
- Field values live in `AnalyseKontekst` via `annonse_endret`/`cv_endret` so they survive navigation to `/resultat` and back; never in browser storage.
- On «Analyser» with empty/whitespace fields: no request; `TOM_TEKST` text under each empty field (icon ✕ + text, `aria-invalid`, `aria-describedby`), a summary at the top listing errors when more than one, focus to the first error field. The button is never silently disabled.
- Server errors with `felt` (`TOM_TEKST`, `ANNONSE_FOR_LANG`, `SPRAK_FOR_KORT`, `SPRAK_IKKE_STOTTET` with `felt`) render under that field; errors without a field (`SPRAK_ULIKT`, `TIDSAVBRUDD`, `UGYLDIG_SVAR`, `GRENSE_TIME`, `INTERN_FEIL`, `BARE_TESTPAR`) render in the error state card with «Prøv igjen». Text from `meldinger.ts`; texts always kept. `SPRAK_IKKE_STOTTET` for the CV says «CV-en …».
- Progress card in normal mode shows «Det kan ta opptil 15 sekunder.». Same double-submit guard.
- Demo mode unchanged (cards); posting own texts in demo yields `BARE_TESTPAR` with «I demomodus kan du bare analysere testparene. Velg et av dem.» (already the case through 1.9's edit form — add a backend test with a kanttilfelle text in demo mode).
- Backend tests through the adapter-free route (normal-mode app with a spy port) for the kanttilfeller: `ulikt-sprak` → 422 `SPRAK_ULIKT` with `detaljer {cv: "nb", annonse: "en"}`; `tredje-sprak` → `SPRAK_IKKE_STOTTET` felt `annonse`; `kort-tekst` → `SPRAK_FOR_KORT` felt `annonse`; all with zero port calls. Read the kanttilfelle texts through `adapters/testsett.py` (add `les_kanttilfelle(navn, fil)` there — it stays the only reader).
- `ANNONSE_FOR_LANG` test: 15 001 chars → 400 from the service (not Pydantic).
- e2e (Playwright runs in demo mode): route `/api/status` to `{demomodus:false, ...}` and route `/api/analyse` to fulfil responses, to test the normal-mode form: empty submit errors + focus; field error from a routed `SPRAK_FOR_KORT` felt `annonse`; card error from routed `SPRAK_ULIKT`; success navigates to `/resultat` (fulfil with a recorded-shape result obtained from a real demo analysis first).

**Never:** No client-side length or language checks beyond emptiness; no business logic in the frontend; no browser storage.

</intent-contract>

## Code Map

- `frontend/app/page.tsx` -- normal-mode placeholder to replace; demo branch unchanged.
- `frontend/components/{EndreSkjema,TekstFelt,FremdriftKort,FeilKort}.tsx`, `frontend/lib/{useAnalyseKjoring.ts,AnalyseKontekst.tsx,meldinger.ts,api.ts}`.
- `backend/app/adapters/testsett.py`, `backend/tests/spion.py`, `test_analyse_rute.py`.
- `.docs/testdata/kanttilfeller/` -- `ulikt-sprak/`, `tredje-sprak/`, `kort-tekst/`.

## Tasks & Acceptance

**Execution:**
- `frontend/components/AnalyseSkjema.tsx` (+ shared `TekstFelt`), `frontend/app/page.tsx`.
- `backend/app/adapters/testsett.py` (`les_kanttilfelle`), `backend/tests/test_kanttilfeller.py`.
- `frontend/e2e/egne-tekster.spec.ts`.

**Acceptance Criteria:**
- Given normal mode, when the student submits with both fields empty, then two field errors and a summary appear, focus is on «Stillingsannonse», and no request is sent.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 17 findings — high 0, medium 1, low 11, false 2, maybe-false 3
- findings:
  - `[maybe-false]` `[reject]` Intent: kanttilfelle files never run through the UI — API tests use the real files; UI tests cover placement and kept texts; frontend must not read testdata (AD-8).
  - `[low]` `[reject]` Intent: EndreSkjema behaviour changed slightly — existing endre e2e suite still passes.
  - `[false]` `[reject]` Intent / Blind: CV help text mentions PDF before 2.4 — EXPERIENCE text; story 2.4 follows immediately.
  - `[low]` `[patch]` VerifGap: first normal-mode result could show endring card — e2e asserts absence.
  - `[low]` `[patch]` Blind: lead line removed — restored.
  - `[medium]` `[patch]` Blind: «Prøv igjen» for SPRAK_ULIKT — no retry action; GRENSE_TIME handled in 2.5.
  - `[low]` `[patch]` Blind: 15 000-char test too weak — exact assertions.
  - `[low]` `[patch]` Blind: missing `grenser.kall == []` — added.
  - `[low]` `[reject]` Blind: forventet.md not read by tests — documentation; codes asserted directly.
  - `[maybe-false]` `[reject]` Blind: no e2e with real edge-case texts — same as Intent.
  - `[low]` `[patch]` Blind: over-limit counter / ANNONSE_FOR_LANG e2e — added.
  - `[low]` `[reject]` Blind: 375 px test with long tokens — `overflow-wrap` in text areas; low.
  - `[low]` `[reject]` Blind: no component tests for InndataSkjema — covered by e2e.
  - `[false]` `[reject]` Edge: editing on Analyse clears trinn2/analyse_id — intended by AD-9 (`cv_endret`/`annonse_endret`).
  - `[low]` `[reject]` Edge: unreadable kanttilfelle file raises OSError — test-only helper.
  - `[maybe-false]` `[reject]` Intent: AC5 text not asserted — exists in meldinger.ts and is asserted in 1.9 e2e.
  - `[low]` `[reject]` Intent: extra tests beyond intent — harmless.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of the normal-mode form (empty, with errors) at 390 px and 1280 px, light and dark.

## Auto Run Result

Status: done

**Summary:** Normal-mode Analyse form (`AnalyseSkjema`) with «Stillingsannonse» (help, 15 000 counter) and «CV», lead line, field-level and card errors from a shared `InndataSkjema` (also used by the 1.9 edit form), progress hint for normal mode, texts kept in `AnalyseKontekst`; `Testsett.les_kanttilfelle`; backend tests for the kanttilfeller (SPRAK_ULIKT / SPRAK_IKKE_STOTTET / SPRAK_FOR_KORT without model calls), ANNONSE_FOR_LANG from the service, BARE_TESTPAR in demo.

**Review:** 17 findings; patches: no retry for SPRAK_ULIKT, lead line, stricter kanttilfelle tests, e2e for first-result card absence, ANNONSE_FOR_LANG under the field and over-limit counter. Rest rejected.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots 390/1280 light/dark inspected.
