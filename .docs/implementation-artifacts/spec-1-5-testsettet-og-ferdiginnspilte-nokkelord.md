---
title: 'Story 1.5: Testsettet og ferdiginnspilte nøkkelord'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: 'c62b0284af682965b2bc56fd495ad857d36b50b4'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
warnings: []
deferred:
  - summary: >-
      testpar.json id/sprak validation in Testsett has no negative test.
    evidence: |-
      Committed data is valid; add tmp_path tests with wrong id and sprak "nn".
    location: >-
      backend/app/adapters/testsett.py
    severity: low
---

<intent-contract>

## Intent

**Problem:** Demo mode and the automated tests need the five test pairs and fixed keyword answers without any API key, read through exactly one adapter, plus the language-model port that later stories plug Anthropic into.

**Approach:** Add `testpar.json` per test pair, `adapters/testsett.py` (sole reader of `.docs/testdata/`), the port `adapters/sprakmodell/port.py` with Pydantic models, `DemoKlient`, hand-written keyword recordings derived from each fasit, and `GET /api/demo/testpar`.

## Boundaries & Constraints

**Always:**
- `testpar.json` in each of `01-okonomi`, `02-informatikk`, `03-sykepleie`, `04-ingenior`, `05-laerer`: `{id, fagfelt, stillingstittel, sprak}` (fagfelt in Norwegian: «Økonomi», «Informatikk», «Sykepleie», «Ingeniørfag», «Lærerutdanning»; stillingstittel from the ad's first heading; sprak `nb`/`en`).
- `adapters/testsett.py` is the only code (product and tests) that reads `.docs/testdata/` (except the synonym doc test from 1.4). It locates the folder relative to the repo, reads `cv.md` and `stillingsannonse.md` as UTF-8 and returns their text through `kanoniser` after a light Markdown strip: leading `#` heading markers (`# `, `## `…) and `**` emphasis markers removed; list dashes kept. API: `alle_testpar() -> list[Testpar]` (sorted by id; `Testpar{id, fagfelt, stillingstittel, sprak, cv, annonse}`), `les_fasit(id) -> Fasit{gap: list[str], forventet: list[(nokkelord, klassifisering)]}` parsed from `fasit.md` (tests only), and `les_ferdiginnspilt(prompt_versjon, fingeravtrykk) -> dict | None`, `skriv_ferdiginnspilt(...)` for the recordings folder `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json`.
- Port (AD-6) in `adapters/sprakmodell/port.py`: Pydantic `NokkelordSvar{stillingstittel: str, nokkelord: list[str]}`; a `Sprakmodell` `Protocol`/ABC with `hent_nokkelord(annonse) -> NokkelordSvar`, `generer(skrivemodus, cv, annonse, klassifiserte_nokkelord) -> Trinn2Svar`, `har_svar(skrivemodus, annonse, cv) -> bool`. `Trinn2Svar` is a placeholder Pydantic model for now (filled in Epic 3).
- `DemoKlient(testsett)`: `hent_nokkelord` looks up `fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse)` (annonse canonical); unknown → `AppFeil(BARE_TESTPAR, felt="annonse")`. `har_svar` returns `False` while no step-2 recordings exist (looks up `fingeravtrykk("generer", PROMPT_VERSJON, skrivemodus, annonse, cv)`); `generer` raises `AppFeil(BARE_TESTPAR)` when no recording.
- Recordings for Epic 1 are hand-written from each fasit's «Forventede nøkkelord» table (keywords in table order, `stillingstittel` from testpar.json) and saved as JSON in the port model's shape (`model_dump`), UTF-8, `ensure_ascii=False`, under `PROMPT_VERSJON` from `adapters/sprakmodell/prompter`. Generate them with a small one-off script or test helper, but commit the JSON files.
- `main.py` builds `Testsett` and `DemoKlient` once in demo mode and stores them on `app.state` (normal-mode language model arrives in Epic 2: store `None` and leave a clear seam). `config.py` remains the only env reader; no `if demomodus` outside setup.
- `GET /api/demo/testpar` (router in `api/demo.py`, schema in `api/skjema.py`) returns `[{id, fagfelt, stillingstittel, sprak, cv, annonse}]`, never fasit; outside demo mode `IKKE_FUNNET`. The route gets the test set via a dependency in `api/avhengigheter.py` and must not import `adapters` (AD-3) — expose it through a small service function or an app.state object typed by a protocol in `services/`.
- Tests: fingerprint each test pair's ad read from disk and assert the recording file exists (AD-18); DemoKlient returns the recording and `BARE_TESTPAR` for an unknown ad; `har_svar` is False; route returns 5 pairs without a `fasit` key in demo and 404 `IKKE_FUNNET` in normal mode; architecture test: only `adapters/testsett.py` (and the synonym doc test) reference `testdata`.

**Never:** No `testpar_id` accepted by any analysis route. No frontend reads of testdata. No Anthropic code yet.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Known ad | ad text of `01-okonomi` | `NokkelordSvar` with the 13 fasit keywords in order | none |
| CRLF ad | same ad with `\r\n` line endings, after `kanoniser` | same recording found | none |
| Unknown ad | any other text | — | `AppFeil(BARE_TESTPAR, felt="annonse")` |
| Step 2 | any input | `har_svar` → False | none |
| Route demo | `GET /api/demo/testpar` in demo | 200, 5 items sorted by id, keys exactly `id, fagfelt, stillingstittel, sprak, cv, annonse` | none |
| Route normal | same in normal mode | 404 `IKKE_FUNNET` | error contract |

</intent-contract>

## Code Map

- `backend/app/core/tekst.py`, `core/fingeravtrykk.py` -- from 1.3.
- `backend/app/adapters/sprakmodell/prompter/__init__.py` -- `PROMPT_VERSJON = "1"`.
- `backend/app/main.py` -- `lag_app()` builds state; add adapters here.
- `backend/app/api/avhengigheter.py`, `api/skjema.py`, `api/status.py` -- patterns to follow.
- `backend/tests/conftest.py`, `test_arkitektur.py` -- fixtures and import scans.
- `.docs/testdata/<pair>/{cv.md, stillingsannonse.md, fasit.md}` -- read-only inputs.

## Tasks & Acceptance

**Execution:**
- `.docs/testdata/<pair>/testpar.json` ×5.
- `backend/app/adapters/testsett.py` -- reader as above.
- `backend/app/adapters/sprakmodell/port.py`, `demo_klient.py`.
- `.docs/testdata/ferdiginnspilt/1/<fingeravtrykk>.json` ×5.
- `backend/app/services/demo.py` (or similar) -- `liste_testpar()` used by the route.
- `backend/app/api/demo.py`, `api/skjema.py` (`TestparSvar`), `api/avhengigheter.py`, `main.py`.
- `backend/tests/test_testsett.py`, `test_demo_klient.py`, `test_demo_rute.py`; extend `test_arkitektur.py`.

**Acceptance Criteria:**
- Given demo mode, when `GET /api/demo/testpar` is called through Next (`/api/demo/testpar` on :3000), then five pairs are returned without fasit (extend `frontend/e2e/oppstart.spec.ts` with this request).
- Given `uv run pytest`, when run offline without keys, then all tests pass.

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: all pass
- `cd frontend && npm run typecheck && npm test && npm run e2e` -- expected: pass

## Auto Run Result

Status: done

**Summary:** `testpar.json` for five pairs, `adapters/testsett.py` (sole reader of `.docs/testdata/`, light Markdown strip + kanoniser, fasit parser, recordings I/O with path guards), language-model port with `NokkelordSvar`, `DemoKlient`, hand-written keyword recordings under `ferdiginnspilt/1/`, `GET /api/demo/testpar`, eager test-set validation at demo startup.

**Review:** 4 layers; patches: path guards for version/id, eager startup validation (OppstartFeil), product key function + orphan-recording test, fragile substring check removed. Deferred: bad-testpar.json validation tests. Rest rejected (internal files, AD-defined argument order, test-only access).

**Follow-up review recommended:** false.

**Verification:** pytest all pass; typecheck, vitest, Playwright pass.
