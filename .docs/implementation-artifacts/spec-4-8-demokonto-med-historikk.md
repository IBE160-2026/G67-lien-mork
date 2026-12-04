---
title: 'Story 4.8: Demokonto med historikk'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '9c2b99d2916fafc6bcf73661df2ffadd0e6b9829'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-4-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
warnings: ['oversized']
deferred: []
---

<intent-contract>

## Intent

**Problem:** A sensor must be able to log in to a ready-made demo account with history and recurring gaps without registering (FR-27).

**Approach:** In demo mode recreate `demo.db` at startup and seed `demo@seksti-sju.local` / `demo1234` (constants in `config.py`) with one saved analysis per test pair via the same service path as `POST /api/analyser`; document it in the README.

## Boundaries & Constraints

**Always:**
- `services/historikk.seed_demokonto()` called from `main.py` only in demo mode: registers the account (consent given), and for each test pair runs the analysis with the recorded keywords (demo client) and saves it with `navn = stillingstittel` through the same save function the route uses (token + recompute), including the recorded Foreslå step-2 answer if available. Must produce at least one recurring gap (≥2 analyses in the same language sharing an Ikke funnet keyword) — test it via `tilbakevendende_gap`; if the five pairs do not share one, the seeding adds a second saved analysis of one pair with a lightly edited CV (still via the same path) so a recurring gap exists — document the choice.
- Normal mode: no demo account (test).
- Registration remains possible in demo mode; accounts disappear on restart because `demo.db` is recreated.
- README «Demokonto» section: login `demo@seksti-sju.local` / `demo1234`, what it contains, that registration works in demo mode but accounts vanish on restart.
- e2e: log in with the demo account, Historikk shows ≥5 rows and at least one recurring gap.

**Never:** Demo account in normal mode; separate seeding logic that bypasses the save path.

</intent-contract>

## Code Map

- `backend/app/config.py:25-28` -- `DEMO_EPOST`, `DEMO_PASSORD`, `DEMO_DATABASE` already exist. Read-only.
- `backend/app/main.py:150-160` `_bygg_lagring` -- demo mode opens `demo.db` with `ny_fil=True` (recreated every start). `lag_app` (`:~162`) builds `app.state.analyse`, `app.state.forbedre`, `app.state.konto`, `app.state.historikk`, `app.state.testsett`; call seeding after these exist, only when `innstillinger.demomodus`. 41 test call sites use `lag_app(...)`, several with their own `lagring=` (`tests/kontoapp.py`, `test_historikk.py`, `test_historikk_lesing.py`), and some count accounts/rows. Seed only when `lag_app` opened the database itself (`lagring is None`), so tests that pass their own storage keep empty databases; state this in the docstring. Tests for seeding call the seed function directly or build the app without `lagring`, using a temp `database_fil`.
- `backend/app/services/historikk.py` -- `HistorikkService.lagre` (`:465`) is the save path used by `POST /api/analyser` (`api/analyser.py:54`, fields canonicalised by `_felter` `:36`). `tilbakevendende_gap` (`:565`) / `finn_tilbakevendende_gap` (`:379`) to verify the recurring gap. Add module-level `seed_demokonto(...)` here, taking the services and the test set as arguments (no new imports from `adapters/`; use the `TestsettKilde`/`TestparInfo` Protocols from `services/demo.py`).
- `backend/app/services/analyse.py:204` `AnalyseService.analyser(cv, annonse, ...)` -- returns the result incl. `nokkelord` and `nokkelord_token` (demo client gives the recorded keywords). Feed exactly those into `HistorikkService.lagre` (same as the frontend does), with `navn = testpar.stillingstittel`. Text must be canonicalised as the route does (`kanoniser`), or take the canonical `cv`/`annonse` from the analysis result.
- `backend/app/services/forbedre.py:29` `ForbedreService.forbedre(...)` + `adapters/sprakmodell/demo_klient.py:48` `_trinn2(skrivemodus, annonse, cv)` -- recorded step-2 answers; use the Foreslå answer when the demo client has one for the pair (otherwise save without `trinn2`). Pass it in the same JSON shape as `foresporsel.trinn2.model_dump(mode="json")`.
- `backend/app/services/konto.py:135` `KontoService.registrer(epost, passord, samtykke)` -- creates the demo account with consent `True`.
- `.logs/edgar-mork/issues.md` (4.5 item) -- the five test pairs share no Ikke funnet keyword, so a second analysis of one pair is needed for a recurring gap.
- `README.md:120-122` -- «Demokonto» section is a placeholder («Kommer med trinn 3.»).
- `frontend/e2e/historikk.spec.ts`, `frontend/e2e/gap.spec.ts` -- helpers for login, `rader(page)`, the «Gap som går igjen» section. Playwright runs the app in demo mode, so the demo account exists in e2e.

## Tasks & Acceptance

**Execution:**
- `backend/app/services/historikk.py` -- add `seed_demokonto(konto, historikk, analyse, forbedre, testsett)` -- registers `DEMO_EPOST`/`DEMO_PASSORD` (constants passed in or imported from `config` only if `services` may import it under AD-3; otherwise pass them as arguments), then for each test pair (sorted by id) runs `analyse.analyser`, gets the Foreslå step-2 answer when available, and saves through `historikk.lagre`. Then, to guarantee a recurring gap, saves a second analysis of one fixed pair (choose one with several Ikke funnet keywords) with a lightly edited CV (one appended neutral sentence) and `navn = f"{stillingstittel} (runde 2)"`, through the same path. Logs ids only.
- `backend/app/main.py` -- call `seed_demokonto` in `lag_app` when `innstillinger.demomodus` and `lagring is None`; a seeding failure raises `OppstartFeil` with a clear Norwegian message.
- `backend/tests/test_demokonto.py` -- tests: demo mode app (temp DB file, no `lagring` argument) → login with demo credentials works; `historikk.analyser` has ≥6 rows (one per test pair + the second round) named by `stillingstittel`; `tilbakevendende_gap` for the demo account is non-empty with `antall ≥ 2`; each saved analysis' score equals a fresh `analyse.analyser` of the same pair (same path); normal mode (`demomodus=False`, fake language model) has no demo account; registration in demo mode still works.
- `README.md` -- replace the placeholder with the «Demokonto» section per intent, including that the account has one analysis per test pair plus a second round of one pair (why: so a gap recurs).
- `frontend/e2e/demokonto.spec.ts` -- log in with the demo account via the UI, open Historikk: ≥5 rows and the «Gap som går igjen» list has at least one item. Screenshot Historikk for the demo account at 390 and 1280 px (not committed).

**Acceptance Criteria:**
- Given a fresh start in demo mode, when the sensor logs in with `demo@seksti-sju.local` / `demo1234` and opens Historikk, then at least five saved analyses and at least one recurring gap are shown.
- Given normal mode, when the app starts, then no account with `demo@seksti-sju.local` exists.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 24 findings — high 0, medium 2, low 16, false 0, maybe-false 6
- findings:
  - `[medium]` `[patch]` VerifGap/own check: every demo-mode `lag_app` in the suite seeded (suite 80 s → 183 s), docstring wrong — opt-in `demokonto` marker in conftest; docstring fixed.
  - `[medium]` `[patch]` VerifGap: seeded trinn 2 never read back through `GET /api/analyser/{id}` — test added (200, foresla, non-empty forslag).
  - `[low]` `[patch]` Blind: seeding failure not logged — exception type logged at ERROR, no text.
  - `[low]` `[patch]` Edge: `lukk()` raising could replace OppstartFeil — wrapped; test added.
  - `[low]` `[patch]` Blind/Edge: step 2 skipped silently — warning with pair id.
  - `[low]` `[patch]` Intent: seed did not canonicalise `navn`/keywords like `_felter` — `kanoniser` applied.
  - `[low]` `[patch]` Blind: seeding ran before detector warm-up — moved after.
  - `[low]` `[patch]` VerifGap: AD-17 for seeding logs untested — caplog test added (was proposed defer; fix was trivial).
  - `[low]` `[patch]` Blind/Edge: name-keyed dicts could collapse — uniqueness test.
  - `[low]` `[patch]` Blind/Edge: e2e `>= 5` passes without round 2 — test pairs + 1 and «(runde 2)» asserted.
  - `[low]` `[patch]` Blind: README "fem testparene"; shared account not stated — reworded.
  - `[low]` `[reject]` Blind: seeding belongs in its own module — intent names `services/historikk.seed_demokonto`.
  - `[low]` `[reject]` Blind: README should state startup cost — negligible in demo mode.
  - `[low]` `[reject]` Blind: round-2 gaps equal round-1 gaps untested — at least one recurring gap is the requirement and is tested.
  - `[low]` `[reject]` Blind: failure test does not use a real missing pair — the wrapper is tested; the ValueError path is a single explicit raise.
  - `[low]` `[reject]` Blind: e2e duplicates demo credentials — they are documented constants by design (README).
  - `[maybe-false]` `[reject]` Intent: service path vs HTTP route — `HistorikkService.lagre` is the function the route calls; input canonicalisation now matches.
  - `[maybe-false]` `[reject]` Intent: round 2 always added rather than conditionally — documented B2 choice; pairs share no gap (4.5 log).
  - `[maybe-false]` `[reject]` Intent: no step 2 for round 2 — no recorded answer exists for the edited CV.
  - `[maybe-false]` `[reject]` Intent: restart behaviour untested — `ny_fil=True` recreation is existing, tested behaviour from 4.1.
  - `[maybe-false]` `[reject]` Intent: five pairs alone having no gap untested — premise, not a requirement.
  - `[maybe-false]` `[reject]` Intent: Playwright fresh demo start unverified — webServer config starts demo mode (story 1.1).
  - `[low]` `[patch]` Full e2e (pre-existing): `forbedre-skriv-om.spec.ts:156` focus flake — `Trinn2` focus moved into an effect after commit.
  - `[low]` `[reject]` Edge: duplicate of the silent step-2 skip — covered by the patch above.


## Design Notes

The demo data goes through `HistorikkService.lagre` with the analysis' own token, so it is byte-for-byte what a student pressing «Lagre» would produce. The second round of one pair is the documented way to get a recurring gap, because the five test pairs share no Ikke funnet keyword.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of Historikk for the demo account at 390 px and 1280 px, light and dark.

## Auto Run Result

- **Summary:** In demo mode `demo@seksti-sju.local` / `demo1234` is seeded at startup with one saved analysis per test pair (with the Foreslå answer) plus a round 2 of `03-sykepleie`, all through `HistorikkService.lagre`; recurring gaps exist. No demo account in normal mode. README «Demokonto» section.
- **Files changed:** `backend/app/services/historikk.py` (`seed_demokonto`), `backend/app/main.py` (seeding hook, failure handling), `backend/tests/conftest.py` (opt-in marker), `backend/tests/test_demokonto.py` (new), `frontend/e2e/demokonto.spec.ts` (new), `README.md`, `frontend/app/forbedre/page.tsx` (focus race fix).
- **Review:** 13 patch rows (2 medium), the rest rejected with reasons; nothing deferred.
- **Follow-up review recommended:** false. Two medium findings were patched, but both are test and infrastructure fixes, verified by the full suite. No named unverified risk. Patched: high 0, medium 2, low 11.
- **Verification:** `uv run pytest` 877 passed (84 s); typer, typecheck and lint clean; vitest 154 passed; Playwright 155 passed.
- **Residual risks:** round 2 depends on `03-sykepleie` staying in the test set; if it is missing, startup fails with a clear message.

