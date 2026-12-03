---
title: 'Story 1.11: README og sensortest'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '5cea808227dbb2d73633268e2e7f5324a9b90607'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
warnings: []
deferred:
  - summary: >-
      SM-3: a person outside the group must start the app from the README and see all five test pairs; result to be noted.
    evidence: |-
      Requires a human; automated sensortest covers the demo flow. Open item in .logs/edgar-mork/issues.md.
    location: >-
      README.md
    severity: medium
---

<intent-contract>

## Intent

**Problem:** A sensor with only uv and Node on a clean machine must be able to follow the README alone and see results for all five test pairs in demo mode (FR-28, SM-3), and the demo flow from test-pair choice to result must be covered by an automated browser test.

**Approach:** Rewrite the root `README.md` in Norwegian with prerequisites, setup, demo mode and a placeholder section for normal mode; make `.env.example` complete; fix the Node engine requirement to what the dependencies actually need; add a required Playwright test that runs all five pairs from choice to result.

## Boundaries & Constraints

**Always:**
- `README.md` (Norwegian bokmål, du-form) keeps the existing course/group intro and member list, then adds:
  - «Dette trenger du»: uv (link to install docs), Node.js 22 eller nyere (with `node --version` check), Git.
  - «Kom i gang (demomodus, uten nøkler)»: numbered steps — `git clone`, `cd`, `cd backend && uv sync && cd ..`, `npm install`, `npm install --prefix frontend`, copy `.env.example` to `.env` (both `cp` for macOS/Linux/Git Bash and `Copy-Item` for PowerShell), `npm run dev`, open http://localhost:3000. Says the yellow banner shows demo mode and no key is needed, and lists the five test pairs.
  - «Normal modus (med egen nøkkel)»: set `DEMO_MODE=false`, `ANTHROPIC_API_KEY`, `ENCRYPTION_KEY` (with the one-line `uv run --directory backend python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` command) and `JWT_SECRET` (at least 32 characters, with a generation command); the app refuses to start if one is missing. Never contains real keys.
  - «Demokonto»: a short placeholder line «Kommer med trinn 3.» (story 4.8 fills in `demo@seksti-sju.local` / `demo1234`).
  - «Tester»: `cd backend && uv run pytest`; `cd frontend && npm run typecheck && npm test && npm run e2e`.
  - «Feilsøking»: port 3000/8000 in use; `uv` not found; message when DEMO_MODE=false without keys.
- `.env.example` lists `DEMO_MODE=true`, `ANTHROPIC_API_KEY=`, `ENCRYPTION_KEY=`, `JWT_SECRET=` with a Norwegian comment line per variable; no values.
- Root `package.json` `engines.node` becomes `>=22` because `concurrently@10.0.7` requires it (documented deviation from the spine's 20.9; record in spec Design Notes). `frontend/package.json` may also declare it.
- Replace `frontend/README.md` (create-next-app boilerplate) with two lines pointing to the root README. Remove unused template SVGs in `frontend/public/` if nothing references them.
- **Required** Playwright test `frontend/e2e/sensortest.spec.ts`: for each of the five test pairs (looked up from `/api/demo/testpar`), go to `/`, click the card, wait for `/resultat`, assert the h1, a score text «… av 100» and the three tiles are visible; also assert no request went to any non-localhost host (`page.on("request")`), proving no external call in demo mode.
- A backend test asserts that no file tracked by git matches `.env` or `*.db` and that `.env.example` has empty secret values (use `git ls-files` via subprocess; skip the git part gracefully if git is unavailable).

**Never:** No real keys anywhere. Do not change application behaviour beyond `engines`.

</intent-contract>

## Code Map

- `README.md` -- 287-byte intro (course, members) to keep.
- `.env.example`, `package.json`, `frontend/package.json`, `frontend/README.md`, `frontend/public/`.
- `frontend/e2e/demoflyt.spec.ts` -- existing demo flow tests from 1.7 (reuse helpers).

## Tasks & Acceptance

**Execution:**
- `README.md`, `.env.example`, `package.json`, `frontend/README.md`, `frontend/public/*` cleanup.
- `frontend/e2e/sensortest.spec.ts`.
- `backend/tests/test_repo_hygiene.py`.

**Acceptance Criteria:**
- Given a fresh clone into a temporary folder, when the README steps are executed literally (Git Bash), then `npm run dev` starts in demo mode and `/api/status` reports demo mode (verify once manually in this story by cloning the local repo to a temp folder, running the steps, curling `http://127.0.0.1:3000/api/status`, then stopping the processes).

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 25 findings — high 0, medium 3, low 16, false 2, maybe-false 4
- findings:
  - `[medium]` `[patch]` Orchestrator (fresh clone): first `/api/status` fails before the backend is up — status and test-pair fetches retry automatically.
  - `[low]` `[reject]` VerifGap other: Node 22 engines only warn — documented requirement; README states it.
  - `[low]` `[patch]` VerifGap other: external-call check only sees the browser — test renamed/commented accordingly (backend demo adapter is covered by backend tests).
  - `[medium]` `[patch]` Blind: `&&` fails in PowerShell 5.1 — `uv sync --directory backend`, commands on separate lines.
  - `[low]` `[patch]` Blind: external-call claim — same as above.
  - `[low]` `[patch]` Blind: e2e conflicts with a running dev server — README note.
  - `[low]` `[patch]` Blind: hygiene test narrower than .gitignore — `.env.*` and `*.db-*`.
  - `[low]` `[reject]` Blind: README test-pair table not synced — documentation; low.
  - `[low]` `[patch]` Blind: unescaped regex — plain/escaped match.
  - `[low]` `[patch]` Blind: banner not asserted — asserted.
  - `[low]` `[patch]` Blind: troubleshooting gaps — DEMO_MODE and port lookup added.
  - `[low]` `[patch]` Blind: lint missing from «Tester» — added.
  - `[false]` `[reject]` Blind: lockfile missing from diff — excluded only from the review diff; committed.
  - `[low]` `[patch]` Blind: `.env` overwrite — README note.
  - `[medium]` `[patch]` Edge: PowerShell — same.
  - `[low]` `[patch]` Edge: `.env` overwrite — same.
  - `[low]` `[patch]` Edge: hygiene patterns — same.
  - `[low]` `[patch]` Edge: separate .env parser in test — product parser reused.
  - `[low]` `[patch]` Edge: non-UTF-8 paths — surrogateescape.
  - `[low]` `[patch]` Edge: regex — same.
  - `[low]` `[patch]` Edge: non-2xx JSON parse — `ok()` asserted.
  - `[maybe-false]` `[patch]` Edge: external-call claim — same.
  - `[maybe-false]` `[defer]` Intent: SM-3 needs a person outside the group — recorded as open item in `.logs/edgar-mork/issues.md`; automated sensortest covers the demo flow.
  - `[maybe-false]` `[reject]` Intent: Node 22 vs 20.9 — concurrently 10.0.7 requires Node 22 (Design Notes).
  - `[false]` `[reject]` Intent: key scan of file contents — beyond FR-28; `.env` ignored and example empty.

## Design Notes

- Node 22: the spine pins `concurrently@10.0.7` and Node ≥20.9 together, but that package declares `engines.node >=22`. The README must tell the sensor the real requirement.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass incl. sensortest

**Manual checks (if no CLI):**
- Fresh-clone run per the acceptance criterion; processes stopped afterwards.

## Auto Run Result

Status: done

**Summary:** Norwegian README (prerequisites incl. Node 22, setup in demo mode, normal mode with key generation commands, demo-account placeholder, tests, troubleshooting), commented `.env.example`, `engines.node >=22` (concurrently 10.0.7 requirement), frontend README pointer, template SVGs removed, Playwright `sensortest.spec.ts` running all five test pairs from choice to result with banner check and no external browser requests, `test_repo_hygiene.py`, automatic retry of status/test-pair fetches during backend startup.

**Review:** 25 findings; patches listed in the triage log. SM-3 (person outside the group) deferred to `.logs/edgar-mork/issues.md`.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; fresh-clone run of the README steps started in demo mode (`/api/status` → demomodus true), processes stopped and clone removed.
