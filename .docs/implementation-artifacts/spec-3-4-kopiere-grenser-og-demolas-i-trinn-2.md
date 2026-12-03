---
title: 'Story 3.4: Kopiere, grenser og demolås i trinn 2'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: 'c8d128bd5d0bf6bb91dc1ff43e6f850c6c4ebddc'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-3-context.md'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Students must be able to copy the step-2 text they want as plain text, understand when the 3-generation limit is reached, and in demo mode be told clearly why Forbedre is unavailable for an edited CV. SM-2 must be proven automatically over all recordings.

**Approach:** Add copy buttons to every step-2 text block, the `GRENSE_TRINN2` UI state, the demo lock driven by `trinn2_tilgjengelig`, and an SM-2 test over the recorded answers.

## Boundaries & Constraints

**Always:**
- Copy (reuse `KopierKnapp`, `lib/kopiering.ts`): each suggestion (advice text only, no quote reference), each rewrite (only the rewritten text), the letter outline as a whole (sections with headings and bullet lines, no «Bygger på»), the letter draft as a whole (paragraphs joined by blank lines, no markers or warnings). Plain text only; «Kopiert» for 2 s announced via `aria-live`. No question cards get a copy button. Nothing downloads.
- Limits: `MinneGrenser.reserver_generering` exists from 2.5; verify the service reserves before the first call and never refunds. When `/api/forbedre` returns `GRENSE_TRINN2`, the Forbedre page shows «Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.» above «Lag forslag», and the button is `disabled` with `aria-describedby` to the message until the CV or ad changes (the session is then reset by `cv_endret`/`annonse_endret`). Backend test: 3 generations succeed, the 4th → 429 `GRENSE_TRINN2` with zero port calls; a failed generation still counts.
- Demo lock: in demo mode, when the session result has `trinn2_tilgjengelig: false` (e.g. after an edited CV), the result page's «Forbedre CV og brev» still shows but leads to a Forbedre page in a locked state: explanation «I demomodus finnes forslag bare for testparenes opprinnelige CV. Analyser den opprinnelige CV-en for å prøve Forbedre.» and a link-button «Bruk opprinnelig CV» that re-runs the analysis with the test pair's original CV (fetch it from `/api/demo/testpar` by matching the session `annonse` exactly — this is an equality lookup of the ad to pick the pair, not a CV comparison; the CV is never compared client-side) and then navigates to `/forbedre`. The lock is decided only by `trinn2_tilgjengelig`. In normal mode `trinn2_tilgjengelig` is always true.
- SM-2 test (`backend/tests/test_sm2.py`): for all five pairs × both modes, load the recorded answer via `DemoKlient`, run `kontroller`; assert 100 % of quotes are verbatim in the CV and no suggestion/rewrite text mentions an Ikke funnet keyword (Treff rule).
- e2e: copy buttons for suggestion, rewrite (clipboard equals rewritten text only) and letter draft (no ⚠ text); routed `GRENSE_TRINN2` shows the message and a disabled button; demo lock after editing the CV (edit form → re-analyse → result → Forbedre shows the lock) and «Bruk opprinnelig CV» restores a working Forbedre.

**Never:** No frontend text comparison of CVs; no client-side limit counting; no download.

</intent-contract>

## Code Map

- `frontend/app/forbedre/page.tsx` and step-2 components from 3.2/3.3; `frontend/components/KopierKnapp.tsx`, `frontend/lib/kopiering.ts`; `frontend/app/resultat/page.tsx`; `frontend/lib/useAnalyseKjoring.ts`.
- `backend/app/services/{forbedre,grenser}.py`, `adapters/sprakmodell/demo_klient.py`, `backend/tests/`.

## Tasks & Acceptance

**Execution:**
- Frontend copy buttons + `kopiering.ts` builders (unit-tested), limit state, demo lock, `e2e/forbedre-kopier-grenser.spec.ts`.
- Backend `test_sm2.py`, generation-limit service/route tests.

**Acceptance Criteria:**
- Given the recorded answers for all pairs and both modes, when the SM-2 test runs, then every quote is verbatim and no rewrite mentions an Ikke funnet keyword.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 24 findings — high 0, medium 3, low 14, false 2, maybe-false 5
- findings:
  - `[maybe-false]` `[reject]` Blind: ad text match may fail on normalisation — both sides are canonical (kanoniser); low if true.
  - `[low]` `[patch]` Blind / VerifGap: no-match shows BARE_TESTPAR with useless retry — dedicated text and link.
  - `[low]` `[patch]` Blind: retry repeats the list fetch after analysis failure — hook's provIgjen.
  - `[low]` `[patch]` Blind: edited CV replaced without warning — explanatory sentence.
  - `[medium]` `[patch]` Blind: native disabled removes «Lag forslag» from tab order; double announcement — aria-disabled + guard; single announcement.
  - `[medium]` `[patch]` Blind: identical «Kopier» buttons — contextual aria-labels.
  - `[low]` `[patch]` Blind: e2e copy expectation rebuilt with same algorithm — invariants/fixed text.
  - `[low]` `[patch]` Blind: missing backend tests (demo no limit, fresh budget on changed CV) — added.
  - `[false]` `[reject]` Blind: limit shared between users — AD-10 key is per ad + CV by design.
  - `[low]` `[patch]` Blind: SM-2 gaps (letter sentences, «Bygger på» quotes, hard-coded ids) — extended.
  - `[low]` `[patch]` Intent: limit flag cleared on re-analysis of identical texts — cleared only when texts change.
  - `[maybe-false]` `[reject]` Intent: limit UI tested only with mocked 429 — backend route test covers the real fourth call.
  - `[maybe-false]` `[reject]` Intent: ad text compared in the frontend — lookup of the test pair, not a CV comparison (spec).
  - `[maybe-false]` `[reject]` Intent: marked sentences copied without ⚠ — FR-16 «uten markeringer» removes the marking, not the sentence.
  - `[maybe-false]` `[reject]` Intent: SM-2 keyword rule measured after filtering — that is what the user sees.
  - `[false]` `[reject]` Intent: no-download unchecked — no download feature exists.
  - `[low]` `[patch]` VerifGap: demo lock failure paths untested — e2e.
  - `[low]` `[patch]` VerifGap: earlier answer kept after limit untested — e2e.
  - `[low]` `[reject]` Blind: lock card spacing/heading — cosmetic.
  - remaining low items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

## Auto Run Result

Status: done

**Summary:** Copy buttons (contextual aria-labels) for suggestions (advice only), rewrites (rewritten text only), letter outline and letter draft (plain text, no quotes or warnings); `GRENSE_TRINN2` limit state above «Lag forslag» (`aria-disabled`, `aria-describedby`, focus, kept in session as `trinn2_grense` until CV/ad change), earlier answer stays visible; demo lock on Forbedre driven by `trinn2_tilgjengelig` with «Bruk opprinnelig CV» (re-analyses the pair's original CV, chosen by exact ad lookup) and failure handling; SM-2 test over all five pairs × both modes (100 % verbatim quotes, no Ikke funnet in suggestions, rewrites or unmarked letter sentences); generation-limit tests (normal 3 then 429 with zero model calls, failed attempt counts, demo unlimited, fresh budget on changed CV).

**Review:** 24 findings; patches listed in the triage log (3 medium). The client never compares CV texts (limit flag cleared only on cv_endret/annonse_endret).

**Follow-up review recommended:** false.

**Verification:** pytest 648 passed; typecheck, vitest 99, lint, Playwright 101 passed; screenshots inspected.
