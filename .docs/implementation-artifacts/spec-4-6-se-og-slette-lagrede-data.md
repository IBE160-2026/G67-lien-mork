---
title: 'Story 4.6: Se og slette lagrede data'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: 'a7517002588802070eddb559cd2c31c12fe70b46'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-4-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
warnings: ['oversized']
deferred:
  - summary: >-
      Mine data omits analyses whose name or score cannot be decrypted, so the shown count can be below the DB row count.
    evidence: |-
      Lagring.mine_data reuses list_analyser, which skips undecryptable rows (repo.py, "hoppes over"). Only happens after a changed ENCRYPTION_KEY or corrupted rows; such analyses can still be removed by deleting their CV or the account.
    location: >-
      backend/app/adapters/lagring/repo.py (list_analyser via mine_data)
    severity: medium
---

<intent-contract>

## Intent

**Problem:** Students must see everything stored about them and delete an analysis, a saved CV or the whole account, irreversibly (FR-22, FR-23, SM-6).

**Approach:** `GET /api/mine-data`, `DELETE /api/analyser/{id}`, `DELETE /api/cver/{id}`, `DELETE /api/konto`; Mine data page with confirmation dialogs.

## Boundaries & Constraints

**Always:**
- `GET /api/mine-data` → `{konto: {epost, samtykke_tid, opprettet}, cver: [{id, sprak, opprettet, utdrag}], analyser: [{id, navn, score, sprak, opprettet, lagret_cv_id}]}` with counts equal to the account's DB rows (`utdrag` = first 80 chars of the CV).
- Deletes are explicit per table in one transaction: analysis → its row; saved CV → the CV and analyses using it; account → all analyses, CVs and the account; then the cookie is cleared; an old token then gives `IKKE_INNLOGGET` (the auth dependency checks the account exists). Foreign/missing ids → `IKKE_FUNNET`. 204 on success.
- Frontend: Mine data in the top bar and tab bar (logged in: Analyse, Historikk, Mine data). `/mine-data` (redirect when logged out): `h1` «Mine data», sections «Lagrede CV-er», «Lagrede analyser», «Konto»; delete buttons open a modal confirmation dialog (focus on «Avbryt», focus trap, Esc = Avbryt, focus returns) with EXPERIENCE texts: analysis «Slette analysen «{navn}»? Det kan ikke angres.» («Slett»/«Avbryt»), CV «Slette CV-en og analysene som bruker den? Det kan ikke angres.», account «Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.» («Slett alt»/«Avbryt»). After account deletion: logged-out state, navigate to `/`. «Fant ikke dette.» for IKKE_FUNNET. Deleting the analysis that is open in the session clears `analyse_id`.

**Never:** Soft delete; leftover rows.

</intent-contract>

## Code Map

- `backend/app/adapters/lagring/modeller.py` -- `Konto`, `LagretCv`, `Analyse`; `Analyse.lagret_cv_id` → `lagret_cv.id` and both → `konto.id` are FKs with SQLite FK enforcement on (`__init__.py:_sla_pa_fremmednokler`), so delete order is analyses → CVs → account. Read-only.
- `backend/app/adapters/lagring/repo.py` -- `Lagring`: add `slett_analyse`, `slett_lagret_cv`, `slett_konto` (each one `self._okt.begin()` transaction, explicit `delete(...)` per table, return bool "found") and a `mine_data` read (konto row + CV list with decrypted first 80 chars + analysis list). Reuse `list_analyser` (`:357`) / `list_lagrede_cver` (`:414`) patterns and `self.kryptering.dekrypter`. Ownership is always `WHERE id = :id AND konto_id = :konto_id`.
- `backend/app/services/historikk.py` -- `HistorikkLager` Protocol (`:170`) + `HistorikkService` (`:361`): add `mine_data`, `slett_analyse`, `slett_cv` (raise `AppFeil(Feilkode.IKKE_FUNNET)` when nothing deleted). Logs only ids (AD-17).
- `backend/app/services/konto.py` -- `KontoLager` Protocol (`:71`) + `KontoService` (`:109`): add `slett_konto(konto_id)`.
- `backend/app/api/analyser.py` -- add `DELETE /api/analyser/{analyse_id}` (204), same auth/`_FEIL` pattern as `oppdater_analyse` (`:187`).
- `backend/app/api/cver.py` -- add `DELETE /api/cver/{lagret_cv_id}` (204).
- `backend/app/api/konto.py` -- add `DELETE /api/konto` (204) that deletes and clears the cookie exactly like `logg_ut` (`_cookie_valg()`); add `GET /api/mine-data` in a new `backend/app/api/mine_data.py` registered in `backend/app/main.py` like `api/gap.py`.
- `backend/app/api/avhengigheter.py:77` -- `hent_konto_id` already returns `IKKE_INNLOGGET` when the account row is gone. Read-only; covered by a test.
- `backend/app/api/skjema.py` -- response models `MineDataUt` (+ nested), Norwegian field names as in intent.
- `frontend/lib/api.ts` (+ `npm run typer` regenerates `api-typer.ts`/`openapi.json`) -- `hentMineData`, `slettAnalyse`, `slettCv`, `slettKonto` using `kall` (`:48`); 204 must be treated as ok with no body.
- `frontend/components/LagreDialog.tsx` -- reference for the modal pattern (`showModal`, `cancel`/`close` listeners, `fangFokus` trap). New `frontend/components/BekreftDialog.tsx` follows it; initial focus on «Avbryt».
- `frontend/components/LagreKnapp.tsx:83-96` -- focus return to the trigger must happen in an effect after the dialog unmounts (not `requestAnimationFrame`): the earlier rAF version raced with the modal and lost focus.
- `frontend/app/historikk/page.tsx` -- pattern for a logged-in page: redirect `router.replace(loggInnSti(...))` when `lastet && !konto` (`:82`), abort on unmount, `IKKE_INNLOGGET` → `settKonto(null)`.
- `frontend/components/TopBar.tsx` (`:17`, `:51`), `frontend/components/Fanelinje.tsx` (`:52-55`) -- add «Mine data» (`MINE_DATA_STI = "/mine-data"`) after Historikk, logged-in only.
- `frontend/lib/AnalyseKontekst.tsx:127` -- `lagring_glemt` clears `analyse_id`; `lagringForKonto` (`:144`) gives the session's ids for the current account.
- `frontend/components/Meny.tsx`, `useLoggUt` -- how logout resets the account state; reuse `settKonto(null)` after account deletion.

## Tasks & Acceptance

**Execution:**
- `backend/app/adapters/lagring/repo.py` -- add the three deletes and `mine_data` read -- explicit per-table deletes in one transaction, no cascades configured on the models.
- `backend/app/services/historikk.py`, `backend/app/services/konto.py` -- service methods + Protocol entries -- keep the API layer thin.
- `backend/app/api/{analyser,cver,konto,mine_data,skjema}.py`, `backend/app/main.py` -- routes and models -- 204 on delete; `IKKE_FUNNET` for foreign/missing ids; `DELETE /api/konto` clears the cookie.
- `backend/tests/test_mine_data.py` -- tests: mine-data counts equal DB rows and `utdrag` ≤ 80 chars; deleting an analysis removes one row; deleting a CV removes it and its analyses only; another account's ids → `IKKE_FUNNET` (and nothing deleted); account delete → zero rows with that `konto_id` in all three tables, response clears cookie, replaying the old cookie on `/api/konto/meg` and `/api/mine-data` → `IKKE_INNLOGGET`; all four routes without login → `IKKE_INNLOGGET`.
- `frontend/lib/api.ts` + `frontend/lib/api.test.ts` -- client functions and a test that 204 is ok.
- `frontend/components/BekreftDialog.tsx` -- generic modal confirmation (text, confirm label, busy state with `aria-disabled`, Esc = Avbryt, focus trap, initial focus «Avbryt»).
- `frontend/app/mine-data/page.tsx` -- page per intent; empty sections use the Historikk empty pattern («Ingen lagrede … ennå»); after a delete, refetch; after an analysis delete whose id equals the session's `analyse_id` (via `lagringForKonto`) or a CV delete whose id equals the session's `lagret_cv_id`, dispatch `lagring_glemt`; after account delete: `settKonto(null)` and `router.push("/")`.
- `frontend/components/TopBar.tsx`, `frontend/components/Fanelinje.tsx` -- nav entry.
- `frontend/e2e/mine-data.spec.ts` -- register/log in via the API in the test, save an analysis, open Mine data: sections and counts shown; delete analysis (dialog text, focus on Avbryt, Esc cancels and returns focus, Slett removes it); delete account → `/`, logged-out tabs, logging in again with the old credentials fails. Screenshots at 390 and 1280 px (not committed).

**Acceptance Criteria:**
- Given an account with data, when it is deleted, then no rows reference it and its old cookie gets `IKKE_INNLOGGET`.
- Given a logged-in student on `/mine-data`, when they press «Slett» on an analysis and confirm, then it disappears from Mine data and Historikk, and pressing «Lagre» on the open result afterwards creates a new analysis (POST).
- Given a logged-out visitor, when they open `/mine-data`, then they are redirected to log in with return to `/mine-data`.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 41 findings — high 0, medium 1, low 31, false 4, maybe-false 5
- findings:
  - `[low]` `[reject]` Edge: mine_data reads three sessions, snapshot may be inconsistent under concurrent writes — local single-user app; fix adds restructuring.
  - `[low]` `[reject]` Edge/Blind: ellipsis on exactly-80-char CV, UTF-16 vs code points — cosmetic and rare; fix adds an API field.
  - `[low]` `[reject]` Edge: slicing may split graphemes — cosmetic, rare.
  - `[low]` `[reject]` Edge/Blind: 401 from concurrently deleted account leaves cookie — race between two tabs; cookie is useless anyway.
  - `[false]` `[reject]` Edge: slett_lagret_cv IntegrityError from another account's analysis — `_cv_for_analyse` only reuses CVs with the same konto_id, so no cross-account reference can exist.
  - `[low]` `[reject]` Edge: account change while delete in flight — very rare; adds guard logic.
  - `[low]` `[patch]` Edge: delete that fails after server commit leaves stale row — page reloads on any non-ok delete.
  - `[medium]` `[defer]` Edge/VerifGap/Blind: undecryptable analyses hidden from Mine data — deferred (see frontmatter).
  - `[low]` `[patch]` Blind: stale comment in innlogging.spec.ts — updated.
  - `[low]` `[reject]` Blind: limit 80 duplicated in docs/tests — no runtime drift; documentation only.
  - `[low]` `[patch]` Blind: undecryptable CV renders empty card — «Teksten kan ikke vises.» shown.
  - `[false]` `[reject]` Blind: account delete does not clear session analyse_id — lagringForKonto keys on account email and a PUT to a missing id already falls back to POST (LagreKnapp `glemt`).
  - `[low]` `[patch]` Blind: Back after account delete redirects to login — router.replace("/").
  - `[low]` `[reject]` Blind: no success announcement after delete — focus moves to the section heading, which is announced.
  - `[false]` `[reject]` Blind/VerifGap: DELETE /api/cver declares 400/422/502 — `_FEIL` in cver.py is (401, 404, 500).
  - `[maybe-false]` `[reject]` Blind: FR-22 overview lacks ad/snapshot — intent fixes the response shape; outside intent.
  - `[low]` `[patch]` Blind: "passord" leak assertion cannot fail — now asserts the stored bcrypt hash and password are absent.
  - `[maybe-false]` `[reject]` Blind: ordering tiebreak by random UUID — timestamps carry sub-second precision in tests; would only be low.
  - `[low]` `[reject]` Blind: BekreftDialog lacks unit tests — e2e covers open/Esc/focus/trap.
  - `[low]` `[reject]` Blind: deletion logs lack konto id — ids-only logging satisfied; audit not required.
  - `[low]` `[patch]` VerifGap: no test for undecryptable CV — test_cv_som_ikke_kan_dekrypteres_vises_uten_utdrag_og_kan_slettes added.
  - `[maybe-false]` `[reject]` Intent: atomicity untested by rollback — single `begin()` block by construction; would only be low.
  - `[maybe-false]` `[reject]` Intent: CV-cascade and account paths of analyse_id clearing untested in e2e — direct path tested; other paths fall back safely.
  - `[maybe-false]` `[reject]` Intent: stale lagret_cv_id after CV delete — `_cv_for_analyse` creates a new CV when the candidate is missing.
  - `[false]` `[reject]` Intent: R5 account-missing → IKKE_INNLOGGET vs IKKE_FUNNET — intent states old token gives IKKE_INNLOGGET.
  - remaining low items from the intent audit (Shift+Tab wrap untested, CV IKKE_FUNNET only API-tested, top-bar hidden state tested once, ellipsis untested) — `[low]` `[reject]`: covered by sibling tests or cosmetic.
  - `[low]` `[patch]` Full e2e: historikk.spec.ts:194 compared page text while the button showed «Laster …» — waits for «Lag forslag» (pre-existing flaky test, stabilised).


## Design Notes

Deletes stay explicit in the repo (not ORM cascades) so "no leftover rows" is visible in one place and testable per table. `DELETE /api/konto` mirrors `logg_ut` for cookie clearing so both use `_cookie_valg()`. The account deletion text is the strongest confirmation in EXPERIENCE.md; there is no second step (typing the email) in v1.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of `/mine-data` and the dialogs at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.

## Auto Run Result

- **Summary:** Mine data (`GET /api/mine-data`) and hard deletes of analysis, saved CV (with its analyses) and account (all rows, cookie cleared, old token → IKKE_INNLOGGET); `/mine-data` page with `BekreftDialog`, nav entries in TopBar and Fanelinje.
- **Files changed:** `backend/app/adapters/lagring/{repo,__init__}.py`, `backend/app/services/{historikk,konto}.py`, `backend/app/api/{analyser,cver,konto,mine_data,skjema}.py`, `backend/app/main.py`, `backend/tests/test_mine_data.py`, `frontend/lib/{api,api.test,mineData,mineData.test,stier}.ts`, `frontend/lib/{api-typer.ts,openapi.json}` (generated), `frontend/components/{BekreftDialog,TopBar,Fanelinje}.tsx` (+ icon), `frontend/app/mine-data/page.tsx`, `frontend/e2e/{mine-data,historikk,innlogging}.spec.ts`.
- **Review:** 6 patches applied (all low), 1 medium deferred, the rest rejected with reasons in the triage log.
- **Follow-up review recommended:** false. Patched: high 0, medium 0, low 6.
- **Verification:** `uv run pytest` 851 passed; `npm run typer`, typecheck and lint clean; vitest 154 passed; Playwright 149 passed. Screenshots at 390/1280 px, light/dark, checked by the implementer.
- **Residual risks:** undecryptable analyses are not listed (deferred).

