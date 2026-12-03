---
title: 'Story 2.5: Grenser mot misbruk'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '5209f1eb04bf15f154a3128fc2ee8938a02e7686'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-2-context.md'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** In normal mode nothing stops a client from exhausting the Anthropic budget; NFR-12 caps calls at 20 per hour per client (and later 3 generations per analysis in step 2).

**Approach:** Implement `MinneGrenser` in `services/grenser.py` (sliding 60-minute window, atomic under one lock, both `reserver_kall` and `reserver_generering`), select it in normal mode in `main.py`, and show the limit state on the Analyse screen.

## Boundaries & Constraints

**Always:**
- `MinneGrenser(maks_kall=20, maks_genereringer=3, vindu_sekunder=3600, klokke=time.monotonic)`: `reserver_kall(klient_id)` prunes timestamps older than the window and, if 20 remain, raises `AppFeil(GRENSE_TIME)`; otherwise appends now — all under one `threading.Lock`. `reserver_generering(fingeravtrykk)` counts per fingerprint (no window needed beyond process lifetime; use the same structure), raising `AppFeil(GRENSE_TRINN2)` on the 4th. Stores only client host strings, fingerprints and timestamps — never text. Injectable clock for tests.
- `main.py` selects `MinneGrenser` in normal mode, `IngenGrenser` in demo; grenser code never reads the mode. `klient_id` stays `request.client.host` from the single dependency; forwarding headers never read (test: a request with `X-Forwarded-For` uses the client host).
- Every port call reserves first, including retries (already in the retry helper — verify with a test: UGYLDIG_SVAR then OK consumes 2 of 20).
- Automated test (NFR-12): 20 analyses with a spy port succeed, the 21st returns 429 `GRENSE_TIME` and the spy port was called exactly 20 times; advancing the fake clock by 3601 s allows a call again. Concurrency test: 50 threads calling `reserver_kall` for one client → exactly 20 succeed.
- Frontend: when an analysis returns `GRENSE_TIME`, the Analyse form shows the message «Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen.» above the button, and «Analyser» is disabled (`disabled` + `aria-describedby` pointing at the message — visibly explained, not silently disabled) for the rest of the page session or until the student edits a field (simple local UI state; no timer needed). No request is sent while disabled. e2e with routed status (normal) and routed `/api/analyse` returning 429 `GRENSE_TIME`.

**Never:** No persistence of counters, no text in counters, no reading of `X-Forwarded-For`/`Forwarded`, no limits in demo mode.

</intent-contract>

## Code Map

- `backend/app/services/grenser.py` -- `Grenser` protocol, `IngenGrenser`.
- `backend/app/services/{analyse,forsok}.py`, `backend/app/main.py`, `api/avhengigheter.py` (`hent_klient_id`).
- `backend/tests/spion.py` (counting limits helper), `test_analyse_service.py`.
- `frontend/components/AnalyseSkjema.tsx` (2.3), `frontend/lib/useAnalyseKjoring.ts`.

## Tasks & Acceptance

**Execution:**
- `backend/app/services/grenser.py`, `backend/app/main.py`, `backend/tests/test_grenser.py`, route-level NFR-12 test.
- `frontend/components/AnalyseSkjema.tsx`, `frontend/e2e/grenser.spec.ts`.

**Acceptance Criteria:**
- Given normal mode, when the 21st call within an hour is attempted from the same host, then 429 `GRENSE_TIME` is returned without a language-model call.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 23 findings — high 0, medium 2, low 14, false 3, maybe-false 4
- findings:
  - `[medium]` `[patch]` Edge / Blind / VerifGap: empty client deques never removed — key popped when empty.
  - `[low]` `[reject]` Edge / Blind: generation counters grow per fingerprint — bounded by the 20-calls limit; reset on restart per AD-10.
  - `[low]` `[patch]` Edge: invalid constructor arguments — ValueError.
  - `[medium]` `[patch]` Edge / Blind: focus lost when «Analyser» becomes disabled — focus to the limit message.
  - `[low]` `[patch]` Edge / Blind / VerifGap / Intent: Endre screen gets the limit state untested — e2e added.
  - `[low]` `[patch]` Edge / Blind: concurrency test can hang or hide thread failures — barrier timeout, collected exceptions.
  - `[false]` `[reject]` Edge: generations without window — AD-10: 3 per analysis (fingerprint), no window.
  - `[low]` `[reject]` Blind: exact window edge untested — semantics documented; low.
  - `[low]` `[reject]` Blind: per-process counters — single local process (AD-1).
  - `[low]` `[reject]` Blind: clients without address share a counter — local app; AD-10 accepts a shared local limit.
  - `[low]` `[reject]` Blind: «for the rest of the page session» untested — spec allows local state.
  - `[false]` `[reject]` Blind: GRENSE_TRINN2 without UI — story 3.4.
  - `[low]` `[reject]` Blind: retries spend quota — required by AD-10.
  - `[low]` `[reject]` Blind: long line / repeated string — cosmetic.
  - `[maybe-false]` `[reject]` Intent: limit state is reactive, not known on page load — spec chose local UI state; backend enforces.
  - `[maybe-false]` `[reject]` Intent: button re-enabled by edits, not time — spec; server refuses until the window passes.
  - `[maybe-false]` `[reject]` Intent: e2e uses routed 429 — backend test covers the real 21st call.
  - `[low]` `[reject]` Intent: egne-tekster test narrowed — consistent with new design.
  - `[maybe-false]` `[reject]` Intent: retry reservation only tested at service level — unchanged helper; route test covers counting.
  - `[false]` `[reject]` VerifGap: no gaps — informational.
  - remaining low items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

## Auto Run Result

Status: done

**Summary:** `MinneGrenser` (20 calls per client host per sliding 60 min, 3 generations per fingerprint, one lock, empty entries pruned, argument validation) selected in normal mode, `IngenGrenser` in demo; forwarding headers ignored; analysis form shows the limit message above a disabled «Analyser» with `aria-describedby` and focus on the message, on both Analyse and Endre; NFR-12 route test (21st call → 429 GRENSE_TIME with 20 port calls, window reset after 3601 s).

**Review:** 23 findings; patches: client entry pruning, constructor checks, focus on limit message, Endre e2e, robust concurrency test. Rest rejected (spec chose local UI limit state; generations per AD-10).

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass.
