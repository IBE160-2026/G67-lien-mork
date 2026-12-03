---
title: 'Story 2.1: Ekte nøkkelord fra Claude'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '8eb0a33205cfe3d37a40f19b21084ab67fa99d20'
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

**Problem:** In normal mode the app has no language model (`/api/analyse` returns `INTERN_FEIL`), so a student cannot analyse a real job ad. Keywords must come from Claude, from the ad only, with a versioned prompt template and robust handling of unusable answers and timeouts.

**Approach:** Add `AnthropicKlient` implementing the existing port's `hent_nokkelord` (and `har_svar` → True; `generer` raises `NotImplementedError`-mapped `INTERN_FEIL` until Epic 3), the prompt template module with `PROMPT_VERSJON`, wire it in `main.py` for normal mode, map SDK outcomes to `UGYLDIG_SVAR`/`TIDSAVBRUDD`, and test it with a fake Anthropic client — no network, no key.

## Boundaries & Constraints

**Always:**
- `anthropic==2.14.0` dependency (verify the installed SDK's `messages.parse` signature in `.venv` before coding; use the claude-api skill if available). Only `backend/app/adapters/sprakmodell/anthropic_klient.py` imports `anthropic` — extend the architecture test accordingly.
- Client created once with `anthropic.Anthropic(api_key=..., timeout=30, max_retries=0)`. Model name from `config.MODELL` (`claude-haiku-5-5`) passed in, never hard-coded in the adapter.
- `hent_nokkelord(annonse)` calls `client.messages.parse(model=..., max_tokens=MAKS_TOKENS_NOKKELORD, output_config={"effort": INNSATS_NOKKELORD}, system=<template system text>, messages=[{"role": "user", "content": <template user text with the ad>}], output_format=NokkelordSvar)` and returns `response.parsed_output`. Constants in the adapter: `INNSATS_NOKKELORD = "low"`, `MAKS_TOKENS_NOKKELORD = 4000`. If the installed SDK names a parameter differently, follow the SDK and note it.
- Only the ad text goes into the request (NFR-11); never the CV.
- Outcome mapping inside the adapter: `stop_reason` in {`refusal`, `max_tokens`, `model_context_window_exceeded`} or `parsed_output is None` or a Pydantic/JSON parse error → `AppFeil(UGYLDIG_SVAR)`; `anthropic.APITimeoutError` → `AppFeil(TIDSAVBRUDD)`; `anthropic.APIConnectionError`, `RateLimitError`, `APIStatusError` (incl. 5xx, overloaded) → `AppFeil(UGYLDIG_SVAR)`; `AuthenticationError`/`PermissionDeniedError` → `AppFeil(INTERN_FEIL)`. Never log the ad or the response text; never put SDK exception text into the AppFeil.
- `NokkelordSvar` validation also rejects answers violating the form: each keyword 1–3 words (split on whitespace), non-empty, ≤ 60 chars; list length ≤ 15 (more → `UGYLDIG_SVAR`). Do this in the adapter after parsing (keep the Pydantic model shape unchanged so recordings stay compatible).
- Prompt template `backend/app/adapters/sprakmodell/prompter/nokkelord.py` (Norwegian/English-neutral instruction text, written in Norwegian): asks for 10–15 keywords from the ad, in the ad's language, each 1–3 words in base form as they would appear in a CV («Excel», «prosjektledelse», not «god erfaring med prosjektledelse»), soft skills only as short single words that could stand in a CV («samarbeid», «kommunikasjon»), no vague phrases («positiv innstilling»), no duplicates, ordered as they appear in the ad, plus `stillingstittel` (the job title as written in the ad). Exposes `SYSTEM`, `lag_brukermelding(annonse)`. Bump `PROMPT_VERSJON` from `"1"` to `"2"` and move/re-key the existing hand-written recordings to `ferdiginnspilt/2/` (fingerprints change with the version — regenerate keys via the test-set adapter; content unchanged) so demo mode keeps working until story 2.2 records real answers.
- `main.py`: normal mode builds `AnthropicKlient(api_key=innstillinger.anthropic_api_key, modell=innstillinger.modell)` and the `AnalyseService` with it; demo mode unchanged. `config.py` remains the only env reader.
- Retries stay in the existing `services/forsok.py` helper (budget 2, `TIDSAVBRUDD` not retried). Dedup / FA / INGEN handling already exists in `services/analyse.py` — reuse.
- Tests with a fake client object injected into `AnthropicKlient` (constructor accepts an optional pre-built client): success, each stop_reason, parse failure, timeout, connection error, too many/too long keywords, request contains the ad and not a CV marker, constants used. Service-level test: fake port returning UGYLDIG_SVAR then success → 200 after 2 calls; UGYLDIG_SVAR twice → 502 `UGYLDIG_SVAR`; timeout → 504 after one call. Normal-mode app test with a stub `AnthropicKlient` → `/api/analyse` returns 200 (replaces the old INTERN_FEIL test).

**Never:** No real API calls in tests. No `anthropic` import outside the adapter. No CV in the keyword request. No streaming.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Success | fake parse → `NokkelordSvar(stillingstittel="X", nokkelord=[12 items])` | same object returned | none |
| Refusal | `stop_reason="refusal"` | — | `UGYLDIG_SVAR` |
| Max tokens | `stop_reason="max_tokens"` | — | `UGYLDIG_SVAR` |
| No parsed output | `parsed_output=None` | — | `UGYLDIG_SVAR` |
| Long keyword | «god erfaring med prosjektledelse i team» | — | `UGYLDIG_SVAR` |
| 16 keywords | list of 16 | — | `UGYLDIG_SVAR` |
| Timeout | raises `APITimeoutError` | — | `TIDSAVBRUDD`, not retried |
| Retry success | port: UGYLDIG_SVAR then OK | analysis 200, 2 calls | none |
| Retry exhausted | UGYLDIG_SVAR ×2 | 502 `UGYLDIG_SVAR` | error contract |
| NFR-11 | request inspection | only ad text in `messages` | none |

</intent-contract>

## Code Map

- `backend/app/adapters/sprakmodell/port.py` -- `NokkelordSvar`, `Sprakmodell` protocol.
- `backend/app/adapters/sprakmodell/demo_klient.py`, `adapters/testsett.py` -- recordings keyed by `PROMPT_VERSJON`.
- `backend/app/adapters/sprakmodell/prompter/__init__.py` -- `PROMPT_VERSJON = "1"`.
- `backend/app/services/{analyse,forsok}.py` -- service + retry helper.
- `backend/app/main.py` -- `_bygg_adaptere`; normal mode currently leaves the model `None`.
- `backend/tests/spion.py`, `test_analyse_service.py`, `test_analyse_rute.py`, `test_arkitektur.py`, `test_testsett.py` (recordings tests, orphan test).
- `.docs/testdata/ferdiginnspilt/1/` -- hand-written recordings to re-key under version 2.

## Tasks & Acceptance

**Execution:**
- `backend/pyproject.toml`/`uv.lock` -- `anthropic==2.14.0`.
- `backend/app/adapters/sprakmodell/anthropic_klient.py`, `prompter/nokkelord.py`, `prompter/__init__.py`.
- `.docs/testdata/ferdiginnspilt/2/*.json` (re-keyed), remove `ferdiginnspilt/1/`.
- `backend/app/main.py`.
- `backend/tests/test_anthropic_klient.py`; update `test_analyse_rute.py`, `test_arkitektur.py`.
- `npm run typer` if the OpenAPI output changes (status `prompt_versjon` value is runtime only, so likely no change).

**Acceptance Criteria:**
- Given normal mode with keys, when the app starts, then `/api/status` reports `demomodus: false`, `prompt_versjon: "2"`, and `/api/analyse` uses `AnthropicKlient` (verified with a stub in tests).
- Given all suites, when run offline without a key, then they pass.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 30 findings — high 0, medium 6, low 17, false 2, maybe-false 5
- findings:
  - `[medium]` `[patch]` Edge: `</stillingsannonse>` in the ad breaks the delimiter — tag text escaped.
  - `[medium]` `[patch]` Edge: 400/404/422 retried as UGYLDIG_SVAR — mapped to INTERN_FEIL.
  - `[maybe-false]` `[reject]` Edge: 429 retried immediately — one extra call at most; budget 2.
  - `[low]` `[patch]` Edge: unstripped keywords — stripped.
  - `[low]` `[patch]` Edge: empty title — UGYLDIG_SVAR.
  - `[low]` `[patch]` Edge: any ValueError caught — narrowed to ValidationError/JSONDecodeError.
  - `[low]` `[patch]` Edge: httpx2 undeclared — dev dependency.
  - `[medium]` `[patch]` Blind: 400/404 — same.
  - `[maybe-false]` `[reject]` Blind: 429 — same.
  - `[medium]` `[patch]` Blind: SDK env fallback (key, base URL, log) — required key, explicit base_url, comment on ANTHROPIC_LOG.
  - `[medium]` `[patch]` Blind: prompt injection — same as Edge.
  - `[low]` `[patch]` Blind: prompt omits adapter limits — limits stated.
  - `[low]` `[patch]` Blind: title unchecked — same.
  - `[low]` `[patch]` Blind: httpx2 — same.
  - `[low]` `[patch]` Blind: catch-all branch untested — test added.
  - `[low]` `[reject]` Blind: except-order comment — tested via route timeout test.
  - `[low]` `[reject]` Blind: dead guard in avhengigheter — harmless.
  - `[low]` `[patch]` Blind: inconsistent strip/word count — strip first.
  - `[low]` `[patch]` VerifGap: malformed output through real SDK untested — parametrized test.
  - `[low]` `[patch]` VerifGap: catch-all untested — same.
  - `[low]` `[patch]` VerifGap other: httpx2 — same.
  - `[maybe-false]` `[defer]` VerifGap other / Intent: version-2 recordings are the old hand-written ones — re-recorded with Claude in story 2.2.
  - `[medium]` `[patch]` Intent: normal-mode path never driven with the real adapter — normal-mode route test with fake SDK client.
  - `[false]` `[reject]` Intent: dedup/FA/INGEN unchanged — existing service from 1.6 covers it; new normal-mode test asserts FA.
  - `[maybe-false]` `[reject]` Intent: transport errors as UGYLDIG_SVAR — closest existing code (AD-15); TIDSAVBRUDD kept separate.
  - `[false]` `[reject]` Intent: UI retry not exercised — error card with «Prøv igjen» exists since 1.7.
  - `[maybe-false]` `[reject]` Intent: real API acceptance unverified — verified when recording in 2.2.
  - `[low]` `[reject]` Blind: form check misses case-duplicates/control chars — service dedup handles duplicates.
  - `[low]` `[reject]` Edge: various low — covered above.
  - `[low]` `[reject]` Intent: NFR-11 only in demo wiring — new normal-mode test also covers it.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run e2e` -- expected: pass

## Auto Run Result

Status: done

**Summary:** `AnthropicKlient` (only `anthropic` importer; `messages.parse(output_format=NokkelordSvar)`, `claude-haiku-5-5` from config, timeout 30, max_retries 0, effort low / 4000 tokens, explicit base URL, required key), Norwegian keyword prompt template with escaped ad and stated limits, `PROMPT_VERSJON` 2 with recordings re-keyed, outcome mapping (UGYLDIG_SVAR / TIDSAVBRUDD / INTERN_FEIL), normal mode wired in `main.py`.

**Review:** 30 findings; patches listed in the triage log (6 medium). Deviation from spec: 400/404/422 map to INTERN_FEIL (deterministic, not retried). Deferred: version-2 recordings are still the hand-written ones until story 2.2.

**Follow-up review recommended:** false.

**Verification:** pytest pass (offline, no key, no real API calls); typecheck, vitest, Playwright pass.
