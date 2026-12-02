---
title: 'Story 1.1: Starte appen med én kommando'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '47dbb64bd589e89cffd073ae9d5754036212fb72'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
warnings: [oversized]
deferred:
  - summary: >-
      Root engines says node >=20.9 (AD-1) but concurrently 10.0.7 requires node >=22.
    evidence: |-
      package-lock.json lists concurrently engines node >=22; spine pins both values. Tested on Node 26.
    location: >-
      package.json:5
    severity: low
---

<intent-contract>

## Intent

**Problem:** The repo has no application code. A sensor must be able to start the app locally with one command (`npm run dev`) without any API keys, and every later story needs the scaffold: Next.js frontend, FastAPI backend, config, error contract, logging, architecture tests and a Playwright harness.

**Approach:** Scaffold `frontend/` with `create-next-app@16.4.6`, a uv/FastAPI `backend/` following the hexagonal layout in the architecture spine, a root `package.json` that runs both with `concurrently`, `GET /api/status`, the full error contract (AD-15), privacy-safe request logging (AD-17), and test harnesses (pytest, frontend unit tests, Playwright in demo mode).

## Boundaries & Constraints

**Always:**
- Follow ARCHITECTURE-SPINE.md AD-1, AD-2, AD-3, AD-6 (status only), AD-7 (config only), AD-14, AD-15, AD-16 (none yet), AD-17, AD-18 (`.gitattributes` only). Versions from the spine's Stack table.
- Only `backend/app/config.py` reads environment variables. Process env overrides values from the repo-root `.env` file; empty value = missing. If `DEMO_MODE` is missing/empty, default to demo mode (`true`).
- In normal mode (`DEMO_MODE=false`) startup fails with a clear Norwegian message naming the missing/invalid variable(s) (never their values) when `ANTHROPIC_API_KEY` is missing, `ENCRYPTION_KEY` is not a valid Fernet key, or `JWT_SECRET` is shorter than 32 chars. In demo mode missing keys are generated in memory.
- Every API error body is `{"feil": [{"kode", "felt", "detaljer"}]}`; codes and HTTP statuses only in `core/feilkoder.py`; never echo submitted values.
- Logs contain only route path, method, status, duration (ms) and error code.
- Secrets are never printed, logged or committed. `.env` and `*.db` stay ignored.

**Never:** Docker, Postgres, Redis or other external services. No business logic in routes. No hand-written API types. No `anthropic`/`sqlalchemy` dependency yet. Do not touch `.docs/planning-artifacts/`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Status in demo | `DEMO_MODE=true`, no keys | `GET /api/status` → 200 `{"demomodus": true, "prompt_versjon": "<PROMPT_VERSJON>", "modell": "claude-haiku-5-5"}` | none |
| Normal mode, no keys | `DEMO_MODE=false`, empty secrets | config/app build raises a startup error listing the bad variable names | process exits non-zero |
| Normal mode, valid keys | valid Fernet key, 32+ char secret, API key | app builds, status `demomodus: false` | none |
| Unknown route | `GET /api/finnes-ikke` | 404 `{"feil":[{"kode":"IKKE_FUNNET","felt":null,"detaljer":null}]}` | handler for HTTPException |
| Validation error | malformed JSON body to a test-only route with a Pydantic model | 400 `UGYLDIG_FORESPORSEL`, body contains no submitted value | RequestValidationError handler |
| Unknown exception | route raising `RuntimeError("hemmelig")` | 500 `INTERN_FEIL`, "hemmelig" absent from body and logs | generic handler |
| App error | service raises `AppFeil(Feilkode.TOM_TEKST, felt="cv")` | 400 with that kode and felt | AppFeil handler |

</intent-contract>

## Code Map

- `frontend/` -- does not exist; create with `npx create-next-app@16.4.6 frontend --yes` (non-interactive). Keep template files incl. `frontend/AGENTS.md`.
- `.env` (repo root, ignored) -- already exists with `ANTHROPIC_API_KEY` only. Do not print it.
- `.gitignore` -- already ignores `.env`, `test-results/`, `playwright-report/`; lacks `*.db`, `blob-report/`, `playwright/.cache/`.
- `.docs/testdata/` -- read-only here.
- Spine "Kildetre" and "Consistency Conventions" define file names and the route table.

## Tasks & Acceptance

**Execution:**
- `frontend/` -- scaffold; set `cacheComponents: false`, `rewrites` `/api/:path*` → `http://127.0.0.1:8000/api/:path*` and `experimental.proxyTimeout: 90_000` in `next.config.ts`; pin `typescript` to exactly `5.9.3`; `<html lang="nb">`; replace template home with a minimal Norwegian placeholder page titled «Seksti-sju» (real frame comes in 1.2); add scripts `typecheck` (`tsc --noEmit`), `test` (vitest run), `e2e` (`playwright test`).
- `frontend/lib/meldinger.ts` -- `Record<Feilkode, string>`-style map with one Norwegian text per error code from EXPERIENCE.md Voice and Tone (sensible du-form text for codes it does not cover, e.g. `UGYLDIG_FORESPORSEL`, `INTERN_FEIL`, `IKKE_FUNNET` «Fant ikke dette.»), plus a lookup that turns any unknown code/shape into `INTERN_FEIL`. `SPRAK_ULIKT` text is a function of `{cv, annonse}` language names.
- `frontend/lib/meldinger.test.ts` -- vitest: parses member names from `backend/app/core/feilkoder.py` and fails if any lacks a text; tests the unknown→INTERN_FEIL fallback.
- `frontend/playwright.config.ts` + `frontend/e2e/oppstart.spec.ts` -- install `@playwright/test@1.65.1` (Chromium is already in `%LOCALAPPDATA%/ms-playwright`; only run `npx playwright install chromium` if missing). `webServer` runs repo-root `npm run dev` with env `DEMO_MODE=true`, url `http://127.0.0.1:3000`, timeout 180 s, `reuseExistingServer: false`. Test: page loads with «Seksti-sju», and `request.get('/api/status')` through Next returns `demomodus: true`.
- `package.json` (root) -- `engines.node >= 20.9`, devDependency `concurrently@10.0.7`, script `dev` running backend (`uv run --directory backend uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log`) and frontend (`npm --prefix frontend run dev`) with `-k` kill-others.
- `backend/pyproject.toml`, `backend/.python-version` (3.12), `uv.lock` -- uv project; deps fastapi, uvicorn, pydantic, cryptography; dev group pytest, httpx (spine versions). pytest config `testpaths = ["tests"]`.
- `backend/app/config.py` -- `Innstillinger` dataclass built by `les_innstillinger(miljo: Mapping | None = None, env_fil: Path | None = None)`; constants `MODELL = "claude-haiku-5-5"`, demo account constants for later; database file name chosen by mode (`demo.db`/`app.db` in `backend/`); raises `OppstartFeil` with a clear message in normal mode.
- `backend/app/main.py` -- `lag_app(innstillinger=None)` factory + module-level `app`; builds state once on `app.state`; registers handlers (AppFeil, RequestValidationError, StarletteHTTPException, Exception) and the logging middleware; includes routers. On `OppstartFeil` print the message to stderr and exit non-zero.
- `backend/app/core/feilkoder.py` -- `Feilkode(StrEnum)` with every code in AD-15 and its HTTP status (e.g. a `status` mapping); `AppFeil(Exception)` with `kode`, `felt`, `detaljer`.
- `backend/app/core/__init__.py`, `services/__init__.py`, `adapters/__init__.py`, `adapters/sprakmodell/prompter/__init__.py` (`PROMPT_VERSJON = "1"`), `api/__init__.py` -- package skeleton.
- `backend/app/api/avhengigheter.py`, `backend/app/api/status.py`, `backend/app/api/skjema.py` -- `StatusSvar` Pydantic model; route reads state only via `Depends` functions in `avhengigheter.py`.
- `backend/app/logg.py` (or in main) -- middleware logging `metode rute status varighet_ms feilkode` via `logging`; never bodies, query strings or exception text.
- `backend/tests/` -- `test_config.py`, `test_status.py`, `test_feilkontrakt.py`, `test_logg.py` (caplog: a request carrying a CV sentence and a raised exception leaves no trace of the text), `test_arkitektur.py` (ast scan: `core/` must not import api/services/adapters/anthropic/sqlalchemy/httpx/pypdf/os file I/O modules; `api/` must not import `adapters`).
- `.env.example` -- `DEMO_MODE=true`, `ANTHROPIC_API_KEY=`, `ENCRYPTION_KEY=`, `JWT_SECRET=`.
- `.gitignore` -- add `*.db`, `blob-report/`, `playwright/.cache/`. `.gitattributes` -- `.docs/testdata/** text eol=lf`.

**Acceptance Criteria:**
- Given a clean checkout with `.env.example` copied to `.env`, when `npm install` (root and `frontend/`) and `npm run dev` run, then the frontend serves on :3000, `/api/status` through Next returns demo mode, and no key was needed.
- Given `DEMO_MODE=false` and missing keys, when the backend starts, then it exits with a message naming the variables and no secret values.
- Given the test suites, when `uv run pytest` (backend), `npm run typecheck`, `npm test` and `npm run e2e` (frontend) run, then all pass offline without an API key.

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 31 findings — high 0, medium 5, low 17, false 6, maybe-false 3
- findings:
  - `[low]` `[defer]` Blind: engines `>=20.9` vs concurrently 10.0.7 requiring node >=22 — spine pins both; kept AD-1 value, deferred as a spine conflict.
  - `[false]` `[reject]` Blind: lockfiles missing — they exist and are committed; diff excluded them only for review size.
  - `[low]` `[reject]` Blind: no setup script / README — README is story 1.11's scope.
  - `[medium]` `[patch]` Blind: e2e waits only for frontend — webServer url changed to `/api/status` through Next.
  - `[medium]` `[patch]` Blind: `typecheck` fails on fresh clone (LayoutProps) — script runs `next typegen` first.
  - `[low]` `[patch]` Blind: HTTP handler drops `exc.headers` — headers passed through; 405→400 mapping kept (AD-15 has no 405 code).
  - `[low]` `[reject]` Blind: `_handter_ukjent` shadowed by middleware — redundant safety net, no user harm.
  - `[medium]` `[patch]` Blind: unmatched paths logged raw (AD-17) — placeholder `<ukjent>` logged.
  - `[low]` `[reject]` Blind: inline `#` comments in `.env` — clear startup error results; adding parsing is extra complexity.
  - `[false]` `[reject]` Blind: demo keys regenerate each start — by design: AD-14 recreates `demo.db` each start.
  - `[low]` `[reject]` Blind: architecture test misses fastapi/random/builtins.open — not required by AD-3 list.
  - `[low]` `[reject]` Blind: FELT drift between ts/py — fallback is null, not wrong; low.
  - `[false]` `[reject]` Blind: TS type generation missing — story 1.6 scope (AD-16) by intent.
  - `[low]` `[reject]` Blind: ruff `noqa` without ruff — cosmetic.
  - `[low]` `[patch]` Blind: SQLite side files not ignored — `*.db-*` added.
  - `[low]` `[reject]` Blind: hard-coded ports — fixed by spine design.
  - `[low]` `[reject]` Edge: duplicate of engines finding (see above, defer).
  - `[low]` `[reject]` Edge: `.env` PermissionError/UnicodeDecodeError traceback — rare.
  - `[low]` `[reject]` Edge: inline comments — duplicate.
  - `[maybe-false]` `[reject]` Edge: exception after response start leaves response unfinished — would need streaming route; none exist; low if true.
  - `[maybe-false]` `[reject]` Edge: status 500 logged on disconnect — log-only inaccuracy, low.
  - `[maybe-false]` `[reject]` Edge: `_send_intern_feil` raising on gone client — low if true.
  - `[medium]` `[patch]` Edge: raw path logging — same root as Blind finding; patched.
  - `[low]` `[patch]` Edge: 405/429 headers — same as Blind; patched.
  - `[low]` `[patch]` Edge: prototype-key language names — `Object.hasOwn`.
  - `[low]` `[patch]` Edge: TOM_TEKST felt pdf/null shows ad text — fixed mapping.
  - `[low]` `[patch]` Edge: SPRAK_IKKE_STOTTET felt null blames ad — «Teksten».
  - `[medium]` `[patch]` Edge: e2e readiness — same as Blind; patched.
  - `[medium]` `[patch]` VerifGap: BOM/`export` `.env` untested — tests added.
  - `[low]` `[patch]` VerifGap: parameterised route logging untested — test added.
  - `[false]` `[reject]` VerifGap other: lockfiles — committed.
  - Intent audit (descriptive): fresh-clone/README path → story 1.11 (`false` for this story); AD-14 demo.db reset/seed → Epic 4 storage (`false`); AD-17 full scenario test → story 1.6 (`false`).

## Design Notes

- Repo-root `.env` is located from `config.py` as `Path(__file__).resolve().parents[2] / ".env"`; parse simple `KEY=VALUE` lines yourself (no python-dotenv needed).
- Status route never imports adapters (AD-3): `main.py` imports `PROMPT_VERSJON` and stores it on `app.state`.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: all pass
- `cd frontend && npm run typecheck && npm test` -- expected: no errors, all pass
- `cd frontend && npm run e2e` -- expected: Playwright passes (starts app in demo mode itself)
- `git status --porcelain` -- expected: no `.env`, `*.db`, `node_modules`, Playwright reports listed

## Auto Run Result

Status: done

**Summary:** Scaffolded Next.js 16.4.6 frontend (rewrites + proxyTimeout, cacheComponents false, TS 5.9.3), uv/FastAPI backend with hexagonal skeleton, `config.py` (sole env reader, demo default, normal-mode key validation), `GET /api/status`, AD-15 error contract with handlers, AD-17 logging middleware, `meldinger.ts` with coverage test, architecture tests, root `npm run dev` via concurrently, Playwright harness in demo mode.

**Files:** `package.json` (dev script), `.env.example`, `.gitattributes`, `.gitignore`; `backend/app/{config,main,logg}.py`, `backend/app/core/feilkoder.py`, `backend/app/api/{status,skjema,avhengigheter}.py`, `backend/tests/*`; `frontend/next.config.ts`, `frontend/lib/meldinger.ts(+test)`, `frontend/playwright.config.ts`, `frontend/e2e/oppstart.spec.ts`, `frontend/app/{layout,page}.tsx`.

**Review:** 31 findings; 13 rows patched (5 medium, 8 low; grouped to 8 fixes), 1 deferred (engines), the rest rejected with reasons in the triage log.

**Follow-up review recommended:** false — no high patched; medium patches were small and verified by tests.

**Verification:** `uv run pytest` 36 passed; `npm run typecheck` ok; `npm test` 12 passed; `npm run e2e` 2 passed.

**Residual risks:** Node 20/21 vs concurrently engines; Starlette TestClient httpx deprecation warning.
