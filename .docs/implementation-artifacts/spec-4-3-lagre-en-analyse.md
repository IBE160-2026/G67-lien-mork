---
title: 'Story 4.3: Lagre en analyse'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '3c4364a0d831a69ef67cd88c767c4f337c36f7bb'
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

**Problem:** A logged-in student wants to save an analysis (with its step-2 text) under a name and update it later in the same session; content must be encrypted at rest (FR-19, NFR-6).

**Approach:** Add `LAGRET_CV` and `ANALYSE` tables with Fernet-encrypted content, `services/historikk.py` with save/update following AD-19 (server recomputes; never trusts client score), `POST /api/analyser` and `PUT /api/analyser/{id}`, and the «Lagre» dialog on Resultat and Forbedre.

## Boundaries & Constraints

**Always:**
- Tables: `LagretCv {id, konto_id, cv_kryptert, sprak, opprettet}`; `Analyse {id, konto_id, lagret_cv_id, navn_kryptert, annonse_kryptert, score_kryptert, resultat_kryptert (JSON of the server's AnalyseResultat), trinn2_kryptert (JSON or null), sprak, opprettet, endret}`. Only ids, `konto_id`, `lagret_cv_id`, timestamps, `sprak` unencrypted. Every repo function takes `konto_id` and filters on it; no fetch-by-id-alone.
- `POST /api/analyser` `{navn, cv, annonse, nokkelord, nokkelord_token, lagret_cv_id?, trinn2?}` (auth via dependency): canonicalise, verify token (invalid → `NOKKELORD_UGYLDIG`), recompute the analysis through the analysis service (no port call — keywords come from the token), store the server's own result; if `trinn2` present, re-run `trinn2_kontroll`-style quote verification against the CV on the stored step-2 data (it is already in `ForbedreSvar` segment form: verify every quote's plain text with `sitat_i_cv`, and every `markert_nokkelord` consistency is not required) → `SITATKONTROLL_FEILET` on failure; `lagret_cv_id` reused only if it belongs to the account and its decrypted text equals `cv`, else a new `LagretCv`. Returns `{id, navn}`. `navn` 1–120 chars after trim (else `UGYLDIG_FORESPORSEL`).
- `PUT /api/analyser/{id}` same body: update that row (only if it belongs to the account, else `IKKE_FUNNET`).
- Frontend: «Lagre» (secondary) on Resultat and Forbedre. Logged out → client navigation to `/logg-inn?neste=<current path>` (session kept). Logged in → small dialog (modal, focus trap, Esc closes, focus returns) with «Navn på analysen» prefilled with `stillingstittel`, «Lagre»/«Avbryt»; on success dispatch `lagret` with `analyse_id` and show «Lagret som «…»» for 3 s (`aria-live`). With `analyse_id` present → `PUT`. Errors via the error contract texts.
- Test reading raw DB columns: no CV sentence, ad sentence or result text readable.

**Never:** Accept client score/classification; store plaintext content; browser storage.

</intent-contract>

## Code Map

- `backend/app/adapters/lagring/` (4.1), `services/analyse.py` (`klassifiser_med_token`, analysis), `core/sitatkontroll.py`, `api/skjema.py`, `api/avhengigheter.py` (`hent_konto_id`).
- `frontend/app/{resultat,forbedre}/page.tsx`, `lib/AnalyseKontekst.tsx` (`lagret` action, `analyse_id`).

## Tasks & Acceptance

**Execution:**
- Backend: models/repo, `services/historikk.py` (`lagre`, `oppdater`), `api/analyser.py`, tests (encryption, token, recompute ignores client fields, lagret_cv reuse, PUT ownership, trinn2 re-check).
- Frontend: `components/LagreDialog.tsx`, buttons, `lib/api.ts` (`lagreAnalyse`, `oppdaterAnalyse`), e2e (demo: register+login, analyse, save, «Lagret som», save again → PUT; logged out → redirected to login and back).

**Acceptance Criteria:**
- Given a saved analysis, when the DB columns are read directly, then no sentence of the CV, ad or result is readable.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 38 findings — high 0, medium 6, low 21, false 3, maybe-false 8
- findings:
  - `[low]` `[patch]` VerifGap / Blind: PUT→POST fallback untested — e2e.
  - `[medium]` `[patch]` VerifGap / Blind: analyse_id survives account change — ids tied to account.
  - `[false]` `[reject]` Blind / Intent: generated files missing from diff — excluded from review diff only.
  - `[medium]` `[patch]` Blind: frontend never reuses saved CV — `lagret_cv_id` returned and sent.
  - `[medium]` `[patch]` Blind / Edge: orphaned LAGRET_CV on update — deleted when unreferenced.
  - `[low]` `[patch]` Blind: foreign keys not enforced — PRAGMA foreign_keys=ON.
  - `[maybe-false]` `[reject]` Blind: SITATKONTROLL_FEILET as 502 for client-tampered step 2 — code/status fixed in AD-15/AD-19.
  - `[low]` `[patch]` Blind: names with line breaks/control chars — collapsed/rejected.
  - `[maybe-false]` `[reject]` Blind: no rate limit on saves — local app; logged-in only.
  - `[low]` `[patch]` Blind / Edge: schema bounds missing — max_length.
  - `[low]` `[patch]` Blind: silent no-op before account loads — aria-disabled busy state.
  - `[low]` `[patch]` Blind / Edge: dialog can close mid-save — close blocked.
  - `[low]` `[patch]` Blind: no maxLength on name field — 120.
  - `[low]` `[patch]` Blind / Edge: trinn2 language not checked — sprak must match.
  - `[low]` `[patch]` Blind: encryption log check too narrow — all hemmelig strings.
  - `[low]` `[patch]` Blind: inconsistent JSX comment — unified.
  - `[low]` `[patch]` Edge: own CV not tried before new row — tried.
  - `[low]` `[patch]` Edge: FK violation after account deletion → 500 — IKKE_INNLOGGET.
  - `[low]` `[patch]` Edge: trinn2 indices out of range — rejected.
  - `[low]` `[reject]` Edge: grapheme vs code point length — low.
  - `[low]` `[patch]` Edge: session changes during save await — snapshot check.
  - `[low]` `[patch]` Edge: save while step 2 generating — disabled.
  - `[low]` `[patch]` Edge: fallback POST failure keeps stale id — cleared.
  - `[low]` `[patch]` Intent: 3 s duration and Registrer route untested — e2e.
  - `[maybe-false]` `[reject]` Intent: hard NOKKELORD_UGYLDIG instead of refetch — AD-19 requires a valid token for saving.
  - `[maybe-false]` `[reject]` Intent: name rule 1–120 — spec.
  - `[maybe-false]` `[reject]` Edge: Esc blocked during save — prevents losing errors.
  - `[low]` `[reject]` Intent: «navn» added to error fields — documented deviation; AD-15 list to be updated by the group (issues.md).
  - remaining items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.

## Auto Run Result

Status: done

**Summary:** `LAGRET_CV` and `ANALYSE` tables with Fernet-encrypted content (FKs on), `services/historikk.py` save/update per AD-19 (valid token required, server recomputes via `analyser_med_token`, stores its own result, re-checks step-2 quotes, language and indices, CV reuse only for same account and identical text, orphaned CV removed on update), `POST`/`PUT /api/analyser` returning `{id, navn, lagret_cv_id}`, «Lagre» on Resultat and Forbedre with a modal name dialog (prefilled job title, focus trap, Esc, 120 chars), «Lagret som «…»» for 3 s, logged-out flow via login/registration back to the session, ids tied to the saving account.

**Review:** 38 findings; patches listed in the triage log (6 medium). Deviations noted for the group: error field `navn` (AD-15 list) and the reducer action `lagring_glemt` (AD-9 list).

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots inspected.
