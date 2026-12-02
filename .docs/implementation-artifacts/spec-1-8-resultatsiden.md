---
title: 'Story 1.8: Resultatsiden'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '30676c76385030f5742586703fa74c71821eb7f3'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/direction-myke-kort.html'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** `/resultat` currently shows only a heading and the score number. The student must see, keyword by keyword, why the CV hits or misses, plus the gap analysis they can copy — all rendered from the API result without any computation in the frontend.

**Approach:** Build the full result page from `AnalyseResultat` in `AnalyseKontekst` following the EXPERIENCE sketch (desktop and 375 px) and the mockup: ring score, three stat tiles, KI/Kode pills, collapsible classification groups with keyword cards and quotes, gap card with copy, no-gap success card.

## Boundaries & Constraints

**Always:**
- Header: `h1` «Slik treffer CV-en din annonsen» (keep focus/aria-live from 1.7) and `stillingstittel` below it.
- Ring score (`ring-score`): 180 px SVG ring, 23 px stroke, Treff segment then Delvis treff segment (hit/partial colours, 2 px surface gap), number in the centre (ring-number token) and «av 100»; the ring segment lengths come from `fordeling` and the number from `score` — no client computation beyond converting given counts to arc lengths for drawing. Accessible name «Score 58 av 100» (`role="img"` + `aria-label`). «Kode» pill next to it.
- Three tiles always in one row (also at 375 px; «Ikke funnet» may wrap, never truncated), order Treff («✓ Treff»), Delvis treff («◐ Delvis treff»), Ikke funnet («✕ Ikke funnet»), number from `fordeling`, «Kode» pill.
- Section «Nøkkelord fra annonsen» (`h2`) with the dashed «✦ KI» pill (accessible text «Laget av språkmodellen (KI)»; Kode pill «Regnet ut av vanlig kode»). No explanation box.
- Classification groups as `details`/`summary`, open by default, groups with 0 keywords hidden, summary text «Treff · 7» with icon; inside, keyword cards in two columns at container ≥700 px, one column below.
- Keyword card: status badge (icon + text, never colour only), keyword text, quote in «» where `deler` with `uthevet` render as `<mark>` with weight 900 and 2 px underline and no background colour, `overflow-wrap: anywhere`; Delvis treff adds «Synonym: «JS»»; Ikke funnet shows «Verken nøkkelordet eller noe synonym står i CV-en».
- `merknader` containing `FA_NOKKELORD` shows the `FA_NOKKELORD` text from `meldinger.ts` above the keywords.
- Gap card (`h2` «Gapanalyse: dette mangler i CV-en»): numbered list in `gap` order with each keyword and «Annonsen: «…»» from `annonse_sitat` (plain text of its parts) when present; button «Kopier gapanalysen» writes plain text (numbered lines «1. budsjettering – Annonsen: …», no markup) to the clipboard, label becomes «Kopiert» for 2 s, announced via `aria-live`. If `gap` is empty: success state card «✓ Ingen gap. Alle nøkkelordene fra stillingsannonsen er funnet i CV-en» instead.
- English results (`sprak == "en"`): keyword texts, quotes, synonyms and ad excerpts carry `lang="en"`; UI chrome stays Norwegian.
- The frontend never searches text to highlight — highlighting comes only from `uthevet` segments (AD-4). Plain-text copy is built from the given segments/strings only.
- No horizontal scroll at 375 px; matches sketch composition. Do not add buttons/links for features that do not exist yet («Endre CV og analyser på nytt» is story 1.9, «Slik regnes scoren» 1.10, «Forbedre CV og brev» Epic 3, «Lagre» Epic 4).

**Never:** No score/classification computation, no text search, no new API calls on this page, no component library.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Økonomi pair | result of `01-okonomi` | ring label «Score 58 av 100», tiles 7/1/5, groups Treff·7, Delvis treff·1, Ikke funnet·5, gap list of 5 | none |
| Delvis card | Microsoft Excel | badge «◐ Delvis treff», quote with «Excel» in `<mark>`, «Synonym: «Excel»» | none |
| English pair | `02-informatikk` | keyword/quote elements have `lang="en"` | none |
| No gaps | result routed with `gap: []` and no ikke_funnet | success card text, no gap list, Ikke funnet group hidden | none |
| Copy | click «Kopier gapanalysen» | clipboard contains plain numbered text; label «Kopiert» then back after ~2 s | clipboard failure: label unchanged, no crash |
| Few keywords | `merknader: ["FA_NOKKELORD"]` | FA text shown | none |
| Mobile | 375 px | three tiles in one row, no horizontal scroll | none |

</intent-contract>

## Code Map

- `frontend/app/resultat/page.tsx` -- minimal page from 1.7 (heading + score, redirect when no result).
- `frontend/lib/AnalyseKontekst.tsx` -- session state with `resultat`.
- `frontend/lib/api-typer.ts` -- generated `AnalyseResultat`, `NokkelordResultat`, `Sitat` types.
- `frontend/components/{KiPille,KodePille,FeilKort}.tsx` -- from 1.7; reuse.
- `frontend/lib/meldinger.ts` -- `FA_NOKKELORD` text.
- `frontend/e2e/demoflyt.spec.ts` -- demo flow test to extend.

## Tasks & Acceptance

**Execution:**
- `frontend/components/{RingScore,StatFliser,KlassifiseringsGruppe,NokkelordKort,SitatVisning,GapKort,KopierKnapp,TilstandsKort}.tsx`.
- `frontend/lib/kopiering.ts` -- pure function building the gap plain text from the result (unit-tested).
- `frontend/app/resultat/page.tsx` -- compose per sketch.
- `frontend/e2e/resultat.spec.ts` -- matrix rows (use `page.route` to fulfil a no-gap / FA result; grant clipboard permissions in Chromium).

**Acceptance Criteria:**
- Given each of the five test pairs in demo mode, when the result page renders, then score, tiles and groups match the API response and no horizontal scroll occurs at 375 px.

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 30 findings — high 0, medium 4, low 20, false 3, maybe-false 3
- findings:
  - `[medium]` `[patch]` Orchestrator (screenshots): quotes start with list marker «- » — marker stripped in core quote extraction.
  - `[medium]` `[patch]` Orchestrator (screenshots): «JavaScript» Delvis treff from «Node.js» — tokeniser keeps internal dots.
  - `[medium]` `[patch]` Orchestrator (screenshots): «CI/CD» never matches, no ad excerpt — keyword's own separator allowed.
  - `[low]` `[patch]` VerifGap: ring geometry untested — pure `ringSegmenter` + unit tests.
  - `[maybe-false]` `[reject]` VerifGap other / Blind / Intent: ring filled to score vs segments from fordeling — kept: ring fill equals shown score; documented in code.
  - `[low]` `[patch]` Blind: empty quote renders «» — treated as missing.
  - `[low]` `[patch]` Blind: line breaks in copied excerpt — whitespace collapsed.
  - `[false]` `[reject]` Blind: zero keywords shows success card — API returns INGEN_NOKKELORD (422), never a result.
  - `[low]` `[reject]` Blind: Treff without quote shows no evidence — core always returns a quote for Treff/Delvis.
  - `[low]` `[patch]` Blind: two-column layout untested — e2e at 1280/390.
  - `[low]` `[patch]` Blind: keyword h3 without group heading — group h3 in summary, keyword h4.
  - `[low]` `[reject]` Blind: «Kopiert» announced twice — matches UX-DR37 (label + aria-live).
  - `[low]` `[reject]` Blind: weak clipboard-error test — behaviour covered; low.
  - `[low]` `[reject]` Blind: leftovers (lang helper, count mismatch, separator at track) — cosmetic.
  - `[medium]` `[patch]` Edge: Delvis arc can vanish by rounding — minimum arc.
  - `[low]` `[patch]` Edge: sliver when no Delvis — Treff = fill.
  - `[low]` `[patch]` Edge: score out of range — clamped for drawing.
  - `[low]` `[patch]` Edge: success card when gap unresolved — only on empty `gap`.
  - `[low]` `[patch]` Edge: duplicate gap index keys — composite key.
  - `[low]` `[patch]` Edge: empty annonse_sitat — same as Blind.
  - `[low]` `[patch]` Edge: empty sitat — same.
  - `[false]` `[reject]` Edge: fordeling vs keyword count mismatch — both from the same API result.
  - `[low]` `[patch]` Edge: copied text line breaks — same.
  - `[low]` `[patch]` Edge: KopierKnapp after unmount — guarded.
  - `[low]` `[patch]` Edge: second copy not re-announced — reset live text.
  - `[maybe-false]` `[reject]` Edge: frontend arithmetic on ring (AD-4) — drawing proportions only; no score computed.
  - `[false]` `[reject]` Intent: INGEN_NOKKELORD on result page — reached via the 422 error path on Analyse.
  - `[maybe-false]` `[reject]` Intent: action row missing — buttons belong to 1.9, 1.10, Epic 3 and 4 per spec.
  - `[low]` `[reject]` Intent: «Kopiert» 2 s not asserted exactly — constant is 2000 ms.
  - `[low]` `[reject]` Intent: no-gap/FA tested via routed responses — intended.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of `/resultat` (Økonomi and Informatikk) at 390 px and 1280 px, light and dark, compared with the sketch and mockup.

## Auto Run Result

Status: done

**Summary:** Full result page: ring score (filled to `score`, Treff/Delvis segments via pure `ringSegmenter`), three tiles, KI/Kode pills, collapsible classification groups with keyword cards, quotes with `<mark>` from `uthevet` segments, synonyms, FA note, gap card with plain-text copy and «Kopiert», no-gap success card, `lang="en"` for English pairs. Core fixes found via screenshots: list markers stripped from quotes, internal dots kept in tokens («Node.js»), keyword's own separator allowed («CI/CD»).

**Review:** 30 findings; patches listed in the triage log (3 medium from screenshots, 1 medium ring rounding, plus low fixes). Rest rejected.

**Follow-up review recommended:** false.

**Verification:** pytest pass (incl. SM-1); typecheck, vitest, lint, Playwright pass; screenshots 390/1280 light/dark inspected.
