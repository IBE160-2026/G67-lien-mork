---
title: 'Story 4.5: Tilbakevendende gap'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '15679f7e3262ad70fa16dee6de1c314de3ff5d9e'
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

**Problem:** Students want to see which gaps recur across their saved applications (FR-21).

**Approach:** `GET /api/gap` computed at read time from stored snapshots in `services/historikk.py` using `samme_nokkelord(..., med_synonymer=False)` within one language, shown in Historikk.

## Boundaries & Constraints

**Always:**
- For the account's analyses, collect Ikke funnet keywords per analysis (each keyword counted once per analysis), group across analyses with the same `sprak` using `samme_nokkelord(a, b, sprak, med_synonymer=False)`, keep groups present in ≥2 analyses. Response `{gap: [{tekst, sprak, antall, av}]}` sorted by `antall` desc then text; `tekst` is the form from the newest analysis in the group; `av` is the number of the account's analyses in that language (the «av N» denominator).
- Historikk section `h2` «Gap som går igjen»: list items «SQL: Ikke funnet i 3 av 5 analyser», largest first; fewer than two analyses → «Gap som går igjen vises her når du har lagret to analyser.»; none recurring with ≥2 analyses → «Ingen gap går igjen ennå.»; `lang="en"` on English keyword texts.

**Never:** Store recurring gaps; compare across languages; use synonyms.

</intent-contract>

## Code Map

- `core/klassifisering.samme_nokkelord`, `services/historikk.py`, `api/analyser.py` or new `api/gap.py`, `frontend/app/historikk/page.tsx`.

## Tasks & Acceptance

**Execution:**
- Backend: `tilbakevendende_gap(konto_id)`, route, tests (SQL/sql same gap; different languages separate; counted once per analysis; ordering).
- Frontend: section + e2e (two saved analyses of different test pairs sharing a gap if available; else routed response).

**Acceptance Criteria:**
- Given three saved analyses where «SQL» is Ikke funnet in two and «sql» spelled differently, when Historikk opens, then «SQL: Ikke funnet i 2 av 3 analyser» is shown.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 30 findings — high 0, medium 3, low 17, false 2, maybe-false 8
- findings:
  - `[medium]` `[patch]` Blind / Edge: non-transitive grouping splits a gap — matching groups merged.
  - `[medium]` `[patch]` Blind / Edge: unknown stored `sprak` → 500 — row skipped and logged.
  - `[low]` `[patch]` Blind: parse failure skipped silently — logged by id.
  - `[low]` `[patch]` Blind: one bad keyword drops the whole analysis — only that keyword skipped; shared classification constant.
  - `[low]` `[patch]` Blind: full ORM rows loaded — only needed columns.
  - `[low]` `[reject]` Blind: unbounded work per GET — local app, small data.
  - `[low]` `[patch]` Blind / Edge: gap fetched when fewer than two analyses; double logout — gated on loaded list.
  - `[low]` `[patch]` Blind: no aria-live on the section — added.
  - `[false]` `[reject]` Blind: generated files missing from diff — excluded from review diff only.
  - `[low]` `[patch]` Blind: hard-coded count in e2e — derived.
  - `[low]` `[patch]` Edge: tokenless keywords never grouped — casefold equality.
  - `[low]` `[patch]` Edge: C/C#/C++ merge risk — test.
  - `[maybe-false]` `[reject]` Edge / Blind: `av` vs list count can differ for corrupt rows or other languages — spec defines `av` per language; corrupt rows are exceptional.
  - `[low]` `[patch]` VerifGap: list retry leaves gap section loading — e2e.
  - `[medium]` `[patch]` Implementation: flaky focus assertion in lagre.spec.ts — stabilised.
  - `[maybe-false]` `[reject]` Intent: «av» counts per language (A2) — spec choice («bare innenfor samme språk»).
  - `[maybe-false]` `[reject]` Intent: «Ingen gap går igjen ennå.» not in EXPERIENCE — needed empty state for ≥2 analyses without shared gaps; noted for the group.
  - `[maybe-false]` `[reject]` Intent: duplicates of one pair count twice (G2) — saved rows are the student's analyses; test pairs share no gaps, documented for 4.8.
  - `[maybe-false]` `[reject]` Intent: ordering checked in UI with mocked data — backend tests cover sorting.
  - `[maybe-false]` `[reject]` Intent: sort by count, not share — spec «størst først» by count.
  - remaining items covered above.

### 2026-12-04 — Resumed run (no new reviewer pass)
- verdicts: 1 finding — medium 1
- findings:
  - `[medium]` `[patch]` Full e2e: `lagre.spec.ts` PUT test lost focus after save (the earlier "stabilised" patch was not in the tree) — root cause was a race in `components/LagreKnapp.tsx`: focus moved in `requestAnimationFrame`, which could fire before React removed the modal dialog, so the button behind it was inert. Focus now moves in an effect once `apen` is false. Also added `playwright-report/**` and `test-results/**` to ESLint `globalIgnores`.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.

## Auto Run Result

- **Summary:** `GET /api/gap` computes recurring Ikke funnet gaps at read time from saved snapshots (per language, no synonyms, counted once per analysis). Historikk shows the «Gap som går igjen» section.
- **Files changed:** `backend/app/services/historikk.py` (`tilbakevendende_gap`), `backend/app/api/gap.py` (route), `backend/app/api/skjema.py` (response schema), `backend/app/main.py` (router), `backend/app/adapters/lagring/*` (column read), `backend/tests/test_tilbakevendende_gap.py`, `frontend/components/GapSomGarIgjen.tsx`, `frontend/app/historikk/page.tsx`, `frontend/lib/api.ts`/`api-typer.ts`/`openapi.json`/`api.test.ts`, `frontend/e2e/gap.spec.ts`, `frontend/components/LagreKnapp.tsx` (focus race fix), `frontend/eslint.config.mjs` (ignore Playwright output).
- **Review:** first pass with 30 findings (see triage log); the resumed run patched 1 medium finding. Nothing deferred.
- **Follow-up review recommended:** false. This pass patched one medium finding; the fix was verified with 5 repeated runs and a full e2e run.
- **Verification:** `uv run pytest` 841 passed; `npm run typer`, typecheck and lint clean; vitest 147 passed; Playwright 143 passed; `lagre.spec.ts --repeat-each=5` 40/40 passed.
- **Residual risks:** the test pairs share no gaps, so story 4.8 must seed a recurring gap for the demo account.
