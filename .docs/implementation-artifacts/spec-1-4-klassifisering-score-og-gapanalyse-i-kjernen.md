---
title: 'Story 1.4: Klassifisering, score og gapanalyse i kjernen'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: 'c4ec8536ee1855bbca809ee75a3d2fcdc54d778c'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
  - '{project-root}/.docs/testdata/synonymliste.md'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Score and classification must follow an open, deterministic rule (PRD §3, FR-5–FR-8) implemented once in the pure core, so every surface (result page, re-analysis, step 2, saving, history) gets identical answers.

**Approach:** Add `core/klassifisering.py` (Treff / Delvis treff / Ikke funnet, quotes as segments, duplicate removal, `samme_nokkelord`), `core/score.py` (formula, half-up rounding, distribution), `core/gapanalyse.py` (gap indices in keyword order) and `core/synonymer.json` loaded as a package resource, all with unit tests.

## Boundaries & Constraints

**Always:**
- Tokenisation: CV and keywords are split into word tokens on any non-letter/non-digit character (so `sql-databaser` → `sql`, `databaser`; `CI/CD` → `ci`, `cd`); comparison is case-insensitive (`casefold`) on canonical text (input is already `kanoniser`-ed). A multi-word keyword matches a consecutive token sequence.
- **Treff:** for every token of the keyword, the CV token equals it, or equals it plus an allowed inflection ending on the **last** token of the keyword (nb: `e, en, et, er, ene, a, ar, ane, n, r, ne, s, ers, ens, ets`; en: `s, es, 's`). Norwegian (`sprak == "nb"`) single-token keywords with ≥5 letters also match when the CV token starts with the keyword (first part of a compound) or ends with the keyword optionally followed by an allowed ending (last part). English and shorter keywords: whole word (+ ending) only.
- **Delvis treff:** only when the keyword is not Treff and one of its synonyms (from the same language's list, symmetric pairs, compared with the same rule as Treff) is Treff in the CV; record which synonym (`synonym`, as written in the list).
- **Ikke funnet:** otherwise.
- Quote (`sitat`) for Treff/Delvis treff: the first occurrence in the CV; the quote is the whole line if that line is a list or table line (starts with `-`, `*`, `•`, `|`, or `<digits>.`/`<digits>)`), otherwise the sentence within the line (split after `.`, `!`, `?` followed by whitespace). Returned as `Sitat(deler=[Del(tekst, uthevet)])` where the concatenated `tekst` equals the quote exactly and the matched CV token span (whole tokens, incl. ending/compound) is `uthevet=True`. Same function gives `annonse_sitat` for the keyword in the ad (None if not found).
- `fjern_duplikater(nokkelord, sprak)` keeps first occurrence order, removing later keywords that are `samme_nokkelord(..., med_synonymer=False)` as an earlier one.
- `samme_nokkelord(a, b, sprak, med_synonymer)`: symmetric; casefold; tokenise; strip one allowed ending from each token (longest ending first, keep ≥2 chars); equal token sequences → True; with synonyms also True if a and b (normalised the same way) form a pair in the list. No compound rule.
- **Score:** `(treff + 0.5 × delvis) / antall × 100`, half rounds up, computed with integer arithmetic (no float). 0 keywords → raise `AppFeil(INGEN_NOKKELORD)`. `fordeling {treff, delvis_treff, ikke_funnet}`.
- **Gapanalyse:** list of `indeks` with Ikke funnet, in keyword order.
- Synonyms only in `backend/app/core/synonymer.json` `{"nb": [[a, b], …], "en": […]}` read with `importlib.resources`; a test parses the tables in `.docs/testdata/synonymliste.md` and asserts the same pairs per language. Ensure the JSON is included as package data.
- Core stays pure (AD-3); deterministic.

**Never:** No external NLP/stemming library, no language model, no frontend logic. Do not read `.docs/testdata/` except the synonym-list documentation test (that test may read the file directly; it is a doc consistency test, not product code).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| FR-5 row 1 | `prosjekt` / «ledet prosjektet» (nb) | Treff | none |
| FR-5 row 2 | `prosjektledelse` / «prosjektlederen» | Ikke funnet | none |
| FR-5 row 3 | `R` / «Power BI, Excel» (en) | Ikke funnet | none |
| FR-5 row 4 | `R` / «analyse i R og Python» | Treff | none |
| FR-5 row 5 | `SQL` / «sql-databaser» | Treff | none |
| FR-5 row 6 | `matematikk` / «matematikkdidaktikk» (nb) | Treff | none |
| FR-5 row 7 | `pårørende` / «pårørendesamtaler» (nb) | Treff | none |
| FR-5 row 8 | `design` / «redesign» (en) | Ikke funnet | none |
| FR-5 row 9 | `Excel` / «EXCEL» | Treff | none |
| FR-5 row 10 | `Microsoft Excel` / «Excel» (nb, pair in list) | Delvis treff, synonym «Excel» | none |
| FR-5 row 11 | `JavaScript` / «JS» (en) | Delvis treff, synonym «JS» | none |
| Inflection multiword | `REST API` / «REST APIs» (en) | Treff | none |
| False friend | `økonomistyring` / «økonomi» (nb) | Ikke funnet | none |
| Not in list | `PostgreSQL` / «MySQL» (en) | Ikke funnet | none |
| Hyphen synonym | `HLR` / «hjerte-lungeredning» (nb) | Delvis treff | none |
| Score 63 | 12 kw, 7 T, 1 D | 63 | none |
| Score 58 | 13 kw, 7 T, 1 D | 58 | none |
| Score only D | 3 kw, 0 T, 1 D | 17 (16.67) | none |
| Score half | 4 kw, 0 T, 1 D | 13 (12.5 up) | none |
| Score none | 0 kw | — | `AppFeil(INGEN_NOKKELORD)` |
| Quote line | CV line `- Excel og SQL-rapporter` | whole line, `Excel` uthevet | none |
| Quote sentence | «Jeg liker tall. Jeg ledet prosjektet i 2024. Ferdig.» | «Jeg ledet prosjektet i 2024.» with `prosjektet` uthevet | none |
| Gap order | kw order [A gap, B treff, C gap] | `gap == [0, 2]` | none |
| samme_nokkelord | (`SQL`,`sql`), (`prosjekter`,`prosjekt`) | True both, symmetric | none |
| samme_nokkelord synonyms | (`JS`,`JavaScript`,`en`) | False without, True with synonyms | none |
| Duplicates | [`Excel`, `excel`, `SQL`] | [`Excel`, `SQL`] | none |

</intent-contract>

## Code Map

- `backend/app/core/feilkoder.py` -- `AppFeil`, `Feilkode.INGEN_NOKKELORD`.
- `backend/app/core/tekst.py` -- `kanoniser` (story 1.3); inputs here are already canonical.
- `backend/tests/test_arkitektur.py` -- core purity scan; `importlib.resources` must be allowed.
- `.docs/testdata/synonymliste.md` -- doc tables (Norsk / Engelsk) with columns «Uttrykk A | Uttrykk B | Brukt i testpar».

## Tasks & Acceptance

**Execution:**
- `backend/app/core/synonymer.json` -- pairs from the list.
- `backend/app/core/synonymer.py` -- load once (cached) → `dict[sprak, list[tuple[str, str]]]`.
- `backend/app/core/klassifisering.py` -- dataclasses `Del`, `Sitat`, `Klassifisert(tekst, klassifisering, sitat, synonym)`; functions `klassifiser(nokkelord, cv, sprak)`, `klassifiser_alle(nokkelord_liste, cv, sprak)`, `finn_sitat(...)`, `samme_nokkelord`, `fjern_duplikater`.
- `backend/app/core/score.py` -- `regn_score(klassifiseringer) -> Score(score, fordeling)`.
- `backend/app/core/gapanalyse.py` -- `gap_indekser(klassifiseringer) -> list[int]`.
- `backend/pyproject.toml` -- ensure `synonymer.json` ships as package data (if a build backend is used).
- `backend/tests/test_klassifisering.py`, `test_score.py`, `test_gapanalyse.py`, `test_synonymer.py` -- every matrix row.

**Acceptance Criteria:**
- Given the backend tests, when `uv run pytest` runs offline, then all matrix rows pass and the architecture test still passes.
- Given the same keyword list and CV, when classified twice, then results are identical (determinism test).

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 30 findings — high 0, medium 6, low 19, false 2, maybe-false 3
- findings:
  - `[medium]` `[patch]` Edge: short acronyms lose an ending letter (CSS/CS merged) — stem ≥3 chars required for any ending.
  - `[medium]` `[patch]` Edge: HLA matches the HLR synonym after normalisation — exact-or-ending comparison.
  - `[medium]` `[patch]` Edge: C++/C#/C collapse — `+`/`#` kept in tokens.
  - `[low]` `[patch]` Edge: token-less keyword duplicates — never duplicates, always Ikke funnet.
  - `[medium]` `[patch]` Edge: multi-word match across punctuation («Microsoft. Excel») — only spaces/one hyphen allowed between tokens.
  - `[low]` `[patch]` Edge: «2019. Brukte…» treated as list line — whitespace after marker required.
  - `[low]` `[patch]` Edge: dead `'s` ending — removed.
  - `[low]` `[patch]` Edge: unknown sprak degrades silently — ValueError.
  - `[low]` `[reject]` Edge: mutable synonym cache — internal callers do not mutate.
  - `[low]` `[reject]` Edge: malformed synonym JSON pair — doc-consistency test validates the file.
  - `[low]` `[reject]` Edge: invalid classification value raises ValueError — internal contract.
  - `[low]` `[reject]` Edge: short table row in synonym test — test-only.
  - `[medium]` `[patch]` VerifGap: reverse synonym direction untested — test added.
  - `[low]` `[patch]` VerifGap: compound 5-letter boundary untested — tests added.
  - `[low]` `[patch]` VerifGap other: dead `'s` — same as Edge.
  - `[false]` `[reject]` VerifGap other: package data — `package = false`, read from source tree.
  - `[medium]` `[patch]` Blind: samme_nokkelord prosess/prosesser False, Scala/Scale True — symmetric equal-or-ending comparison.
  - `[low]` `[patch]` Blind: over-merging data/date — same patch.
  - `[medium]` `[patch]` Blind: inflected keyword vs base form in CV — ending rule made symmetric.
  - `[medium]` `[patch]` Blind: C#/C++ — same as Edge.
  - `[medium]` `[patch]` Blind: multi-word across sentence/line/cell — same as Edge.
  - `[low]` `[patch]` Blind: list-line regex — same as Edge.
  - `[low]` `[patch]` Blind: `'s` — same.
  - `[low]` `[patch]` Blind: unknown sprak — same.
  - `[false]` `[reject]` Blind: regning/beregning, skole/skolering Treff — required by PRD compound rule (last/first part, ≥5 letters).
  - `[low]` `[reject]` Blind: duplicated classification helper — cosmetic.
  - `[low]` `[reject]` Blind: mutable frozen dataclass lists — no caller mutates.
  - `[low]` `[reject]` Blind: weak determinism test — core has no sets/hash-ordered output.
  - `[maybe-false]` `[reject]` Intent: «design» vs «redesign» in a Norwegian analysis gives Treff — keyword language = analysis language (AD-5 uses one sprak); low if true.
  - `[maybe-false]` `[reject]` Intent: sentence wrapped across lines quoted partially — FR-7 allows line-bounded quotes for lists; low.
  - `[maybe-false]` `[reject]` Intent: «f.eks.» splits the sentence — low.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: all pass

## Auto Run Result

Status: done

**Summary:** Pure core classification (Treff/Delvis treff/Ikke funnet) with symmetric inflection rule (stem ≥3 chars), Norwegian compound rule (≥5 letters), synonym pairs from `core/synonymer.json`, quotes as segments (sentence or list line), `samme_nokkelord`, `fjern_duplikater`; integer half-up score; gap indices.

**Files:** `backend/app/core/{klassifisering,score,gapanalyse,synonymer}.py`, `core/synonymer.json`, `backend/tests/{test_klassifisering,test_score,test_gapanalyse,test_synonymer}.py`.

**Review:** 30 findings; 8 fix groups patched (6 medium roots: ending normalisation, symmetric Treff, multi-word separators, C#/C++ tokens, reverse-synonym and boundary tests), rest rejected with reasons.

**Follow-up review recommended:** false — no high; patches covered by new targeted tests.

**Verification:** pytest all pass; frontend typecheck/vitest/e2e pass.
