---
title: 'Story 4.7: Tilgangskontroll og sikkerhetstester'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: 'd8a2589805d26e806811e06df2f852cf26ba7364'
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

**Problem:** No student may reach another student's data, even with a known id, and the security properties (encryption, hashing, no personal data in logs, Mine data equals DB rows) must be proven automatically (FR-24, SM-7, SM-9).

**Approach:** Cross-account tests for every account-scoped route, an architecture test that every repository function requires `konto_id`, and the SM-9 security test suite; frontend «Fant ikke dette.» state for foreign ids.

## Boundaries & Constraints

**Always:**
- For two accounts A and B: A cannot GET/PUT/DELETE B's analysis or CV by id (all → 404 `IKKE_FUNNET`, identical to a non-existent id), and B's data is unchanged afterwards; `/api/gap`, `/api/mine-data`, lists only show own data.
- Architecture/inspection test: every public function in `adapters/lagring/repo.py` that reads or writes analyses/CVs has a required `konto_id` parameter (inspect signatures), and no function fetches by id alone.
- SM-9 suite: raw SQLite read shows no CV/ad/result sentence and no plaintext name; `passord_hash` starts with a bcrypt prefix and is not the password; analysing and saving a known CV leaves no sentence of it in captured logs; Mine data counts equal DB row counts.
- Frontend: opening `/historikk` or `/resultat` via a foreign/missing id (if any route takes ids client-side) shows «Fant ikke dette.»; e2e for «Åpne» on a routed 404 shows the text.

**Never:** Different responses for «foreign» vs «missing».

</intent-contract>

## Code Map

- `backend/app/adapters/lagring/repo.py` -- `Lagring`: content functions all take keyword `konto_id` today: `opprett_analyse` (`:279`), `oppdater_analyse` (`:310`), `hent_analyse` (`:357`), `list_analyser`, `list_analyseresultater`, `list_lagrede_cver`, `hent_lagret_cv` (`:447`), `antall_lagrede_cver`, `antall_analyser`, `list_lagrede_cver_med_utdrag`, `mine_data`, `slett_analyse`, `slett_lagret_cv`, `slett_konto`. Account-level functions that legitimately have no `konto_id` (allow-list in the test): `opprett_tabeller`, `lukk`, `opprett_konto`, `finn_konto_med_epost`, `finn_konto_med_id` (takes `konto_id` positionally), `antall_kontoer`. `_cv_for_analyse` (`:~239`) filters candidates by `konto_id`, so a foreign `lagret_cv_id` in a save must create a new CV, never link B's CV.
- `backend/tests/test_arkitektur.py` -- existing AST/import architecture tests; add the signature test here or in `test_tilgang.py` (use `inspect.signature`; a required parameter named `konto_id` with no default; also assert via source/AST that each content function's `select`/`delete`/`get` on `Analyse`/`LagretCv` includes a `konto_id` condition, or document the check as signature + behaviour tests).
- Routes in scope (all use `hent_konto_id`): `api/analyser.py` (POST, PUT `/{id}`, GET list, GET `/{id}`, DELETE `/{id}`), `api/cver.py` (GET list, GET `/{id}`, DELETE `/{id}`), `api/gap.py`, `api/mine_data.py`, `api/konto.py` (`/konto/meg`, DELETE `/konto`).
- Existing test helpers to reuse: `backend/tests/test_mine_data.py` (two-account client setup, sqlite3 row counts, `caplog`, bcrypt-hash check), `test_historikk_lesing.py`, `test_logg.py`, `conftest.py`.
- `frontend/e2e/historikk.spec.ts:245-262` -- routed 404 for «Analyser lagret CV mot ny annonse» already shows «Fant ikke dette.»; `:284-294` routes `**/api/analyser/*` for a 401 on «Åpne». No test yet for «Åpne» with a routed 404. Message text lives in `frontend/lib/meldinger.ts:130`.
- No client route takes an id in the URL (`/resultat` reads the session), so the frontend part is the «Åpne» not-found state only.

## Tasks & Acceptance

**Execution:**
- `backend/tests/test_tilgang.py` -- create -- two accounts A and B with saved analyses and CVs; for every id route (GET/PUT/DELETE analysis, GET/DELETE CV) A on B's id returns 404 with a body byte-identical to A on a random UUID; B's rows (sqlite3 dump of B's `analyse`/`lagret_cv` rows) are unchanged afterwards; A's lists, `/api/gap` and `/api/mine-data` contain none of B's ids or names; POST/PUT by A with `lagret_cv_id` = B's CV creates a new CV owned by A and leaves B's CV untouched; signature test over `Lagring` public methods as in Code Map.
- `backend/tests/test_sikkerhet.py` -- create -- SM-9: after saving a known CV/ad/analysis, read all text columns of `konto`, `lagret_cv`, `analyse` raw via sqlite3: no CV sentence, ad sentence, result keyword sentence or analysis name in plaintext; `passord_hash` starts with `$2` and differs from the password; analyse + save a known CV with `caplog` at DEBUG on all loggers: no CV sentence and no email in records; `/api/mine-data` counts equal raw row counts. Reuse fixtures rather than duplicating helpers where a shared one exists.
- `backend/app/**` -- fix any route or repo function the new tests show leaking (none expected).
- `frontend/e2e/historikk.spec.ts` -- add a test: logged in with one saved analysis, route `**/api/analyser/*` GET to 404 `IKKE_FUNNET`, press «Åpne»: the row shows «Fant ikke dette.» (role alert), URL stays `/historikk`, and the session is unchanged (no navigation to `/resultat`). If the page does not do this today, fix `frontend/app/historikk/page.tsx` so it does.

**Acceptance Criteria:**
- Given two accounts, when A requests B's analysis by id, then 404 `IKKE_FUNNET` is returned exactly as for a random id.
- Given the full backend suite, when it runs, then the signature test fails if a content function in `repo.py` lacks a required `konto_id` (shown by a self-check like `test_arkitekturtesten_fanger_brudd`).

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 26 findings — high 0, medium 2, low 18, false 2, maybe-false 4
- findings:
  - `[medium]` `[patch]` VerifGap/Blind/Edge: AST checker skipped `select(func.count()).select_from(Model)` (4 queries in repo.py) — select_from/join args now count; self-test case added.
  - `[medium]` `[patch]` Blind/Edge: `_filtrerer_pa_konto` accepted any mention of `Model.konto_id` — now requires `Eq` compare inside where/filter; self-test cases added.
  - `[low]` `[patch]` Blind/Edge: `update(...)` and `modeller.Analyse` escaped the checker — included.
  - `[low]` `[reject]` Blind/Edge: raw `text()`, `okt.query`, other modules — not used anywhere in the adapter; would add speculative checks.
  - `[low]` `[patch]` Edge: caplog DEBUG only on root; `seksti_sju` pinned at INFO — logger-specific level and capture assertion.
  - `[low]` `[reject]` Edge: stderr check vacuous for app handler — caplog now covers the app logger; harmless extra check.
  - `[low]` `[patch]` Blind: fixed table list — tables from sqlite_master.
  - `[low]` `[reject]` Blind: WAL/free pages raw bytes — DB not in WAL mode; beyond SM-9's "read the fields directly".
  - `[low]` `[reject]` Blind: short keywords not scanned — keywords live only inside encrypted result JSON; lines ≥25 chars avoid random token collisions.
  - `[low]` `[patch]` Blind: log test happy path only — duplicate registration, wrong password, unknown email added.
  - `[maybe-false]` `[reject]` Blind: 422/500 paths may echo input — no evidence of input logging; error handler logs codes only (test_logg.py).
  - `[low]` `[reject]` Blind: no unauthenticated cases in test_tilgang — covered by test_mine_data.py and Historikk route tests.
  - `[low]` `[reject]` Blind: A deleting own account leaves B untouched — covered by test_mine_data account-delete test with two accounts.
  - `[false]` `[reject]` Blind: PUT validation before ownership leaks existence — body validation does not depend on the id, so B's id and a random id get identical responses.
  - `[false]` `[reject]` Blind: malformed non-UUID id differs — ids are plain strings; lookup returns None → identical 404.
  - `[low]` `[patch]` Blind/Intent: e2e comment implied FR-24 coverage — reworded.
  - `[low]` `[patch]` Edge: e2e session check could pass as null === null — truthy assertions added.
  - `[low]` `[patch]` Blind: unexplained "export omits konto id" assertion — comment added.
  - `[low]` `[patch]` Blind/Edge: `ny_klient(innlogget=False, epost=...)` ignored epost — assertion added.
  - `[low]` `[reject]` Blind: aliased imports / `ruter` naming / two sqlite access styles — cosmetic.
  - `[low]` `[reject]` Blind: function-scoped `ToKontoer` cost, duplicated fixtures — suite time acceptable (~80 s).
  - `[low]` `[reject]` Blind: f-string table names unchecked — test-only helper with fixed callers.
  - `[maybe-false]` `[reject]` Intent: no real two-account e2e — backend proves byte parity, e2e proves rendering; spec chose a routed 404.
  - `[maybe-false]` `[reject]` Intent: no frontend id route — none exists (R3b).
  - `[maybe-false]` `[reject]` Intent: no PUT /api/cver route — CV writes covered via analysis save with foreign lagret_cv_id.
  - `[low]` `[reject]` Intent: uvicorn access logs not exercised — app logs requests via its own logger, which is captured.


## Design Notes

This story is mainly proof, not new behaviour: earlier stories already scope every query by `konto_id`. Tests compare A-on-B responses with A-on-random responses byte for byte, which is what makes «foreign» and «missing» indistinguishable observable.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

## Auto Run Result

- **Summary:** Proof of account isolation (FR-24, SM-7) and the SM-9 security suite; no production code changed because no leak was found.
- **Files changed:** `backend/tests/test_tilgang.py` (new), `backend/tests/test_sikkerhet.py` (new), `backend/tests/kontoapp.py` (new shared helper), `backend/tests/test_mine_data.py` (uses helper), `frontend/e2e/historikk.spec.ts` (Åpne 404 test).
- **Review:** 11 patch rows (all test improvements, 2 medium), the rest rejected with reasons; nothing deferred.
- **Follow-up review recommended:** false. Two medium findings were patched, but both fixes harden the checker and are covered by the self-test; no unverified risk to name. Patched: high 0, medium 2, low 9.
- **Verification:** `uv run pytest` 864 passed; typer, typecheck and lint clean; vitest 154 passed; Playwright 150 passed.
- **Residual risks:** the AST checker is a heuristic for the SQLAlchemy shapes used in repo.py; raw SQL would not be caught.

