---
title: 'Story 1.6: Analyse-API-et'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: 'b1629c204ed5563fc8bd1c26b5ac7d3d5c541d0d'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
warnings: [oversized]
deferred:
  - summary: >-
      No size limits on cv, forrige_cv, nokkelord list or nokkelord_token in POST /api/analyse.
    evidence: |-
      AD-15 defines only the 15 000-character ad limit; very large inputs make classification slow. Local app, low exposure.
    location: >-
      backend/app/services/analyse.py
    severity: low
---

<intent-contract>

## Intent

**Problem:** The frontend needs the complete analysis from one call, computed by the core in a fixed order, with keyword reuse across re-analyses that cannot be forged, and typed for the frontend from the Pydantic models.

**Approach:** Add `services/analyse.py` (AD-21 order, HMAC token, retry helper, limits port), `POST /api/analyse` with the `AnalyseResultat` schema in `api/skjema.py`, OpenAPI export + `npm run typer` generating `frontend/lib/api-typer.ts`, and tests for the test set (SM-1), NFR-11 (spy port), NFR-7 (logs), reuse and `endring`.

## Boundaries & Constraints

**Always:**
- Request `{cv, annonse, nokkelord?: list[str], nokkelord_token?: str, forrige_cv?: str}`; API canonicalises every text field (`kanoniser`) before calling the service (AD-18); response returns canonical `cv` and `annonse`.
- Service order exactly (AD-21): limits (empty/whitespace annonse → `TOM_TEKST` felt `annonse`; empty cv → `TOM_TEKST` felt `cv`; annonse > 15 000 chars → `ANNONSE_FOR_LANG` felt `annonse`; checked in services/core, not Pydantic) → `avgjor_sprak` for annonse and cv → if different `SPRAK_ULIKT` with `detaljer: {cv, annonse}` (no port call) → keywords: reuse if `nokkelord` + valid token for this annonse, else `grenser.reserver_kall(klient_id)` + `sprakmodell.hent_nokkelord(annonse)` through the retry helper → `fjern_duplikater` → `klassifiser_alle` → score → gap → `endring` if `forrige_cv` (canonical, classified against the same list; language of `forrige_cv` not checked).
- 0 keywords → `INGEN_NOKKELORD`; 1–9 → `merknader: ["FA_NOKKELORD"]`.
- **Token** (AD-9), created/checked only in `services/analyse.py`: `<b64url(json {"stillingstittel": …})>.<hex HMAC-SHA256>` with key `JWT_SECRET`, message = JSON of `[fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse), nokkelord_list, stillingstittel]`. Use `hmac.new(key, msg, "sha256")` and `hmac.compare_digest` (no `hashlib` import). Valid token + same list → reuse, `nokkelord_gjenbrukt: true`, `stillingstittel` from token, no port call. Missing/invalid/mismatched → fetch fresh, `nokkelord_gjenbrukt: false`. A malformed token never raises.
- **Retry helper** (AD-20) in `services/forsok.py`: `kall_med_budsjett(fn, budsjett=2)`; retries only on `AppFeil(UGYLDIG_SVAR)` (and later `SITATKONTROLL_FEILET`), never on `TIDSAVBRUDD`; returns the last error code when exhausted. Each attempt is preceded by `reserver_kall` in the caller-provided function.
- **Limits port** (AD-10) in `services/grenser.py`: `Grenser` protocol with `reserver_kall(klient_id)`, `reserver_generering(fingeravtrykk)`; `IngenGrenser` implementation (used in both modes until story 2.5 adds `MinneGrenser`). `klient_id` from `request.client.host` read in one dependency in `api/avhengigheter.py`.
- `trinn2_tilgjengelig = har_svar("foresla", annonse, cv) and har_svar("skriv_om", annonse, cv)`.
- Response `AnalyseResultat` exactly per AD-21: `{cv, annonse, sprak, stillingstittel, nokkelord: [{indeks, tekst, klassifisering, sitat, synonym, annonse_sitat}], score, fordeling {treff, delvis_treff, ikke_funnet}, gap: [indeks], merknader, nokkelord_token, nokkelord_gjenbrukt, trinn2_tilgjengelig, endring | null}`; `Sitat {deler: [{tekst, uthevet}]}`; `endring {forrige_score, ny_score, endrede: [{indeks, fra, til}]}`. Klassifisering values `treff | delvis_treff | ikke_funnet`.
- Services get the language model, limits and settings injected; `main.py` builds `AnalyseService` once; the route gets it via `api/avhengigheter.py`. The route only canonicalises and calls the service.
- **Types (AD-16):** `backend/scripts/eksporter_openapi.py` prints the app's OpenAPI JSON (built with demo settings, no env needed); root `package.json` script `typer` writes `frontend/lib/openapi.json` (git-ignored or committed — choose committed for reproducibility) and runs `openapi-typescript@7.13.0` (frontend devDependency) to `frontend/lib/api-typer.ts` with a header comment «Generert — ikke rediger». Switch `frontend/lib/status.ts` to the generated `StatusSvar` type. Commit the generated file.

**Never:** No business logic in the route; the CV is never passed to `hent_nokkelord`; no `testpar_id`; no CV/ad text in logs; no client-supplied score or classification.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Test pair 01 | cv+annonse of `01-okonomi` | score 58, 13 keywords, gap = indices of the 5 fasit gaps, `Microsoft Excel` delvis_treff with synonym `Excel` | none |
| SM-1 all pairs | each of 5 pairs | ≥4 of 5 fasit gaps found (compare with `samme_nokkelord(..., med_synonymer=True)`), ≤1 false gap | none |
| Determinism + speed | same pair twice | identical JSON; each < 2 s | none |
| Different languages | nb cv + en annonse | 422 `SPRAK_ULIKT` `detaljer {cv:"nb", annonse:"en"}`; spy port not called | error contract |
| Empty annonse | `"  \n"` | 400 `TOM_TEKST` felt `annonse` | error contract |
| Too long | annonse 15 001 chars | 400 `ANNONSE_FOR_LANG` | error contract |
| Unknown ad in demo | own text | 422 `BARE_TESTPAR` | error contract |
| Reuse | second call with `nokkelord` + token from first | `nokkelord_gjenbrukt: true`, spy port call count unchanged | none |
| Forged list | token from first call but list with one keyword changed | fresh keywords, `nokkelord_gjenbrukt: false` | none |
| Garbage token | `"abc"` | fresh keywords, no error | none |
| forrige_cv | cv with an added sentence containing a gap keyword, forrige_cv = original | `endring.forrige_score` < `ny_score`, `endrede` lists that indeks `ikke_funnet → treff` | none |
| Few keywords | spy port returns 5 keywords | `merknader == ["FA_NOKKELORD"]` | none |
| Zero keywords | spy port returns [] | 422 `INGEN_NOKKELORD` | error contract |
| NFR-11 | spy port | `hent_nokkelord` received only the annonse; no argument contains a CV sentence | none |
| NFR-7 | analyse a known CV, a too-long annonse, a spy port raising UGYLDIG_SVAR twice | no sentence from the texts in captured logs | none |
| Retry | port fails `UGYLDIG_SVAR` once then succeeds | success after 2 calls | none |
| Timeout | port raises `TIDSAVBRUDD` | 504 after exactly 1 call | error contract |

</intent-contract>

## Code Map

- `backend/app/core/{tekst,fingeravtrykk,sprak,klassifisering,score,gapanalyse,feilkoder}.py` -- core from 1.3/1.4.
- `backend/app/adapters/sprakmodell/{port,demo_klient}.py`, `adapters/testsett.py` -- from 1.5 (tests use `alle_testpar()` and `les_fasit()`).
- `backend/app/main.py`, `api/avhengigheter.py`, `api/skjema.py`, `api/demo.py` -- wiring patterns.
- `backend/tests/test_logg.py` -- log-capture pattern for NFR-7.
- `frontend/lib/status.ts` -- switch to generated type.

## Tasks & Acceptance

**Execution:**
- `backend/app/services/{analyse,forsok,grenser}.py`.
- `backend/app/api/analyse.py`, `api/skjema.py`, `api/avhengigheter.py`, `main.py`.
- `backend/scripts/eksporter_openapi.py`; root `package.json` `typer`; `frontend/package.json` devDependency `openapi-typescript@7.13.0`; `frontend/lib/api-typer.ts` (generated).
- `backend/tests/test_analyse_service.py`, `test_analyse_rute.py`, `test_testsett_fasit.py` (SM-1), extend `test_logg.py`.
- `frontend/e2e/oppstart.spec.ts` -- one request: POST a test pair through Next → 200 with `score`.

**Acceptance Criteria:**
- Given `npm run typer`, when run, then `frontend/lib/api-typer.ts` is regenerated identically (idempotent) and `npm run typecheck` passes.
- Given all suites, when run offline, then all pass.

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 22 findings — high 0, medium 3, low 15, false 3, maybe-false 1
- findings:
  - `[false]` `[reject]` Blind: generated files missing from diff — excluded from the review diff only; committed with the story.
  - `[medium]` `[patch]` Blind: `typer` redirect truncates openapi.json on failure — Python script writes atomically.
  - `[false]` `[reject]` Blind: shared rate-limit bucket behind the Next proxy — AD-10 explicitly accepts a shared local limit.
  - `[low]` `[defer]` Blind: no size limits on cv/forrige_cv/nokkelord/token — AD-15 defines only the 15 000-char ad limit; deferred.
  - `[low]` `[patch]` Blind: unknown request fields ignored — `extra="forbid"`.
  - `[low]` `[reject]` Blind: token never expires — tied to annonse fingerprint, PROMPT_VERSJON and JWT_SECRET; session-only use.
  - `[low]` `[reject]` Blind: INTERN_FEIL in normal mode before Epic 2 — temporary until story 2.1.
  - `[low]` `[reject]` Blind: retries consume the hourly limit — AD-10: every call, including retries, reserves one of 20.
  - `[low]` `[patch]` Blind: timing assertion flaky — warm-up request before timing.
  - `[low]` `[patch]` Blind: missing tests (e2e testpar[0]) — lookup by id; other cases covered by service tests.
  - `[medium]` `[patch]` VerifGap: committed OpenAPI/types can drift — drift test added.
  - `[low]` `[reject]` VerifGap other: keyword canonicalisation untested — only costs reuse.
  - `[low]` `[patch]` Edge: token-less keywords from the port — filtered before dedup.
  - `[low]` `[patch]` Edge: several token-less keywords survive dedup — same fix.
  - `[low]` `[patch]` Edge: stillingstittel not canonicalised — kanoniser applied.
  - `[low]` `[defer]` Edge: cv/forrige_cv size — same as Blind deferral.
  - `[low]` `[defer]` Edge: nokkelord/token size — same deferral.
  - `[low]` `[reject]` Edge: whitespace forrige_cv skips endring — canonical empty string is correctly "no previous CV".
  - `[false]` `[reject]` Edge: request.client None shared bucket — local app; AD-10 accepts.
  - `[maybe-false]` `[reject]` Edge: limit error hides first UGYLDIG_SVAR — limit error is the actionable one.
  - `[medium]` `[patch]` Edge: typer truncation — same as Blind.
  - `[low]` `[patch]` Edge: e2e testpar[0] — same as Blind.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: all pass
- `npm run typer && git diff --exit-code frontend/lib/api-typer.ts` (repo root) -- expected: no diff after a second run
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

## Auto Run Result

Status: done

**Summary:** `POST /api/analyse` with `services/analyse.py` (AD-21 order, HMAC keyword token with signed job title, filtering of token-less keywords), retry helper `services/forsok.py` (AD-20), limits port `services/grenser.py` with `IngenGrenser`, `AnalyseResultat` schema, OpenAPI export + `npm run typer` → committed `frontend/lib/{openapi.json,api-typer.ts}`; SM-1: all five pairs find 5/5 gaps with 0 false gaps.

**Review:** 22 findings; patches: atomic OpenAPI export, drift test, `extra="forbid"`, token-less keyword filtering + canonical title, e2e lookup by id, warm-up before timing. Deferred: size limits on cv/forrige_cv/keyword list/token. Rest rejected (AD-10 shared local limit, retries count per AD-10).

**Follow-up review recommended:** false.

**Verification:** pytest all pass; typecheck, vitest, lint, Playwright pass.
