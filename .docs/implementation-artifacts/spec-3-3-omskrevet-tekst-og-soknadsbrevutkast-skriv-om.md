---
title: 'Story 3.3: Omskrevet tekst og søknadsbrevutkast (Skriv om)'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '6c826ad4303b9ccaa4bc5f859fbce17ecc1a7de2'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-3-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/key-forbedre.html'
warnings: []
deferred:
  - summary: >-
      Some recorded Skriv om rewrites add framing not present in the CV line; code cannot detect it.
    evidence: |-
      Listed in .docs/testdata/ferdiginnspilt/6/KONTROLL.md under «Må gjennomgås av gruppen før brukertesten».
    location: >-
      .docs/testdata/ferdiginnspilt/6/
    severity: medium
---

<intent-contract>

## Intent

**Problem:** Some students want text they can use: rewritten CV lines next to the original quote and a full cover-letter draft built only on the CV, with sentences that mention a missing skill clearly marked.

**Approach:** Extend the Forbedre path from story 3.2 with `skrivemodus: "skriv_om"`: adapter call with `output_format=SkrivOmSvar`, its prompt template, recordings for the five pairs, and the before/after cards and letter draft in the UI.

## Boundaries & Constraints

**Always:**
- Same route, service, retry budget, limits, outcome mapping and constants as story 3.2; `AnthropicKlient.generer("skriv_om", ...)` → `messages.parse(output_format=SkrivOmSvar)`.
- Prompt `adapters/sprakmodell/prompter/skriv_om.py` (Norwegian instructions; output in CV/ad language): rewrites of CV quotes, each with the exact verbatim quote it replaces and a `nokkelord_indeks` of a Treff or Delvis treff keyword; may use the keyword's exact form for a Delvis treff; never mention Ikke funnet keywords; a cover-letter draft as `avsnitt[].setninger[]` with ≥1 verbatim CV quote per paragraph, neutral professional tone, no new experience, no questions.
- `trinn2_kontroll.kontroller` already handles `SkrivOmSvar` (3.1): rewrites mentioning Ikke funnet are dropped; letter sentences mentioning one get `markert_nokkelord`.
- Record Skriv om answers for the five pairs with `spill_inn.py --trinn2 skriv_om` (5 calls), validated through `kontroller`. `trinn2_tilgjengelig` = `har_svar("foresla") and har_svar("skriv_om")` again.
- Frontend: enable «Skriv om» in the mode radiogroup. Results: «Omskrevne tekster» before/after cards — keyword heading, «Fra CV-en» quote (segments) beside «Omskrevet» text, side by side at container ≥700 px and stacked below; «Spørsmål om det som mangler» as in 3.2; «Utkast til søknadsbrev» — paragraphs; each followed by «Bygger på: «…»» with its quotes; sentences with `markert_nokkelord` rendered on the partial surface with ⚠ and the text «Denne setningen nevner «{nøkkelord}», som ikke står i CV-en. Behold den bare hvis det stemmer.» (from `meldinger.ts`). Switching mode before the next generation keeps the previous answer visible until the new one arrives. `lang="en"` on English content.
- Tests: adapter fake-client test for `skriv_om`; service test with a fake answer where one rewrite mentions an Ikke funnet keyword (dropped) and one letter sentence does (marked); recorded answers for all pairs pass `kontroller`; e2e demo: Skriv om shows before/after cards and the letter; a routed response with a marked sentence shows the ⚠ text.

**Never:** No tone choice; no client-side marking or text search; no download.

</intent-contract>

## Code Map

- Everything from story 3.2: `services/forbedre.py`, `api/forbedre.py`, `adapters/sprakmodell/{anthropic_klient,demo_klient}.py`, `prompter/foresla.py`, `scripts/spill_inn.py`, `frontend/app/forbedre/page.tsx`, its components, `frontend/lib/meldinger.ts`.

## Tasks & Acceptance

**Execution:**
- Backend: `prompter/skriv_om.py`, adapter branch, recordings, `trinn2_tilgjengelig` for both modes, tests.
- Frontend: `components/{FoerEtterKort,Brevutkast,MarkertSetning}.tsx`, mode enabling, `e2e/forbedre-skriv-om.spec.ts`.

**Acceptance Criteria:**
- Given a demo test pair, when the student chooses Skriv om and generates, then rewritten texts beside their original quotes and a letter draft with «Bygger på» quotes per paragraph are shown.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 27 findings — high 0, medium 4, low 16, false 1, maybe-false 6
- findings:
  - `[low]` `[patch]` VerifGap: empty rewrites state untested — e2e.
  - `[low]` `[defer]` VerifGap: marked-sentence count in script output unchecked — diagnostic only.
  - `[maybe-false]` `[reject]` Edge: letter paragraphs outside 3–5 accepted — prompt asks; schema min 1 avoids needless rejections.
  - `[low]` `[patch]` Edge / Blind: Skriv om retry path in spill_inn untested — mode-aware fake + test.
  - `[medium]` `[patch]` Blind: duplicate rewrites of the same quote — later duplicates dropped.
  - `[medium]` `[patch]` Blind: unchanged rewrites — dropped.
  - `[medium]` `[patch]` Blind: added numbers/years not in CV or ad — rewrites with new numbers dropped.
  - `[maybe-false]` `[defer]` Blind: soft added claims in rewrites (01–04) — cannot be detected in code; recorded for the group's manual review (KONTROLL.md, issues.md).
  - `[maybe-false]` `[reject]` Blind: «Bygger på» quotes not tied to sentence content — AD-11 requires verbatim quotes per paragraph only.
  - `[low]` `[reject]` Blind / Intent: language line from CV only — SPRAK_ULIKT guarantees CV and ad share language before step 2.
  - `[low]` `[reject]` Blind: shared helpers across modules / loose typing — cosmetic.
  - `[low]` `[reject]` Blind: no hash guard between prompt text and recordings — documented process (bump PROMPT_VERSJON).
  - `[low]` `[reject]` Blind: tests promise more than they check — kontroller semantics tested separately.
  - `[low]` `[patch]` Blind: old answer shown without notice during run / mode switch — aria-busy and notes.
  - `[low]` `[reject]` Blind: button text «Lag forslag» in Skriv om — EXPERIENCE uses one button text.
  - `[low]` `[patch]` Blind: empty states untested — same as VerifGap.
  - `[low]` `[reject]` Blind: first-person rewrites — style; manual review.
  - `[maybe-false]` `[reject]` Intent: «ett generer-kall» counted at service level — same path.
  - `[maybe-false]` `[reject]` Intent: PROMPT_VERSJON not bumped — new template under current version; fingerprint includes mode.
  - `[maybe-false]` `[reject]` Intent: flagged sentence only with injected data — no recorded letter mentions an Ikke funnet keyword.
  - `[false]` `[reject]` Intent: Kopier missing — story 3.4.
  - remaining low items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of Skriv om results at 390/1280 px, light/dark.

## Auto Run Result

Status: done

**Summary:** Skriv om end to end: `AnthropicKlient.generer` routes by mode (`SkrivOmSvar`, shared settings and escaping), Skriv om prompt, recorded Skriv om answers for the five pairs (all quotes verbatim; 6 real calls), `trinn2_tilgjengelig` requires both modes again, quality rules in `trinn2_kontroll` (drop unchanged rewrites, duplicate-quote rewrites and rewrites with new numbers), Forbedre UI with before/after cards (side by side ≥700 px, stacked below), letter draft with «Bygger på» per paragraph and marked sentences (⚠ + text), notes while an older answer is shown.

**Review:** 27 findings; patches listed in the triage log (3 medium). Deferred: soft added claims in some rewrites need the group's manual review before the user test (KONTROLL.md).

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots inspected; no key in repo.
