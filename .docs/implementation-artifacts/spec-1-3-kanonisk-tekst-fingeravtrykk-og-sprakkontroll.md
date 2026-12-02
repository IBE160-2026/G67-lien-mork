---
title: 'Story 1.3: Kanonisk tekst, fingeravtrykk og språkkontroll'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '6c37ba5cb975412f9de6d1d10efeaa84600537da'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
warnings: []
deferred:
  - summary: >-
      All-languages lingua detector may classify short Bokmål as Danish/Swedish, giving SPRAK_IKKE_STOTTET.
    evidence: |-
      Not observed on inline tests; verify with the five real test pairs in story 1.6 (SM-1 test).
    location: >-
      backend/app/core/sprak.py
    severity: medium (unverified)
---

<intent-contract>

## Intent

**Problem:** All text must be read identically on every machine (CRLF from Git on Windows vs LF from the browser, NFD vs NFC), fingerprints must be computed in exactly one place, and the language of the CV and the job ad must be decided in code without a language model (FR-3, NFR-11).

**Approach:** Add three pure core modules — `core/tekst.py` (`kanoniser`), `core/fingeravtrykk.py` (`fingeravtrykk(*deler)`), `core/sprak.py` (one `lingua` detector with all languages, 30-word rule) — plus unit tests and an architecture test that `hashlib` is used only in `fingeravtrykk.py`.

## Boundaries & Constraints

**Always:**
- AD-5, AD-18 exactly: `kanoniser` = Unicode NFC, `\r\n`/`\r` → `\n`, BOM (`﻿`) and NUL (`\x00`) removed, trailing whitespace on every line removed, leading and trailing empty lines removed. Idempotent.
- `fingeravtrykk(*deler)` = hex SHA-256 of `json.dumps(list(deler), ensure_ascii=False, separators=(",", ":"))` encoded UTF-8. No other code in `backend/app` calls `hashlib`.
- `sprak.py`: one module-level detector built once with all languages (`LanguageDetectorBuilder.from_all_languages()`), exposed via a function that builds it lazily and that `main.py` calls at startup to warm it. Bokmål and Nynorsk → `"nb"`, English → `"en"`, anything else or undetectable → `AppFeil(SPRAK_IKKE_STOTTET, felt)`. Fewer than 30 words → `AppFeil(SPRAK_FOR_KORT, felt)`, checked before detection. Words = runs of Unicode letters/digits (`\w+`-style), counted on the canonical text.
- Public function `avgjor_sprak(tekst: str, felt: str) -> Literal["nb", "en"]` where `felt` is `"cv"` or `"annonse"` and is put on the raised `AppFeil`.
- Core stays pure (AD-3): only `unicodedata`, `json`, `re`, `hashlib` (fingeravtrykk only), `lingua`, `typing`, and `core.feilkoder`.
- Tests run offline without a key.

**Never:** No language model, no network, no file reading in core. Do not decide `SPRAK_ULIKT` here (the analysis service compares the two results in story 1.6). Do not read `.docs/testdata/` from tests in this story (the test-set adapter arrives in 1.5); use inline texts.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| CRLF + trailing spaces | `"﻿A  \r\nB\t\r\n\r\n"` | `"A\nB"` | none |
| NFD | `"pårørende"` | NFC `"pårørende"` | none |
| NUL and lone CR | `"a\x00b\rc"` | `"ab\nc"` | none |
| Leading/trailing blank lines | `"\n\n  \nA\n \n"` | `"A"` | none |
| Idempotent | `kanoniser(kanoniser(x))` | equals `kanoniser(x)` | none |
| Fingerprint stable | `fingeravtrykk("nokkelord", "1", "abc")` twice | identical 64-char hex; different for `("nokkelord","1","abd")`; known value equals manual SHA-256 of `'["nokkelord","1","abc"]'` | none |
| Norwegian CV with English terms | bokmål CV ≥30 words mentioning Excel, Power BI, SQL, stakeholder management | `"nb"` | none |
| Nynorsk | nynorsk paragraph ≥30 words | `"nb"` | none |
| English | English paragraph ≥30 words | `"en"` | none |
| German | German paragraph ≥30 words | — | `AppFeil(SPRAK_IKKE_STOTTET, felt="annonse")` |
| Too short | 29 words | — | `AppFeil(SPRAK_FOR_KORT, felt=<given>)` |
| Empty | `""` | — | `AppFeil(SPRAK_FOR_KORT, ...)` |

</intent-contract>

## Code Map

- `backend/app/core/feilkoder.py` -- `Feilkode`, `AppFeil` from story 1.1; reuse, do not redefine.
- `backend/app/main.py` -- app factory from 1.1; add one call that warms the language detector at startup (before serving).
- `backend/tests/test_arkitektur.py` -- ast import scan from 1.1; extend with the `hashlib` rule.
- `backend/pyproject.toml` -- add `lingua-language-detector==2.2.0`.

## Tasks & Acceptance

**Execution:**
- `backend/pyproject.toml` / `uv.lock` -- add lingua dependency via `uv add`.
- `backend/app/core/tekst.py` -- `kanoniser(tekst: str) -> str` per AD-18.
- `backend/app/core/fingeravtrykk.py` -- `fingeravtrykk(*deler: str) -> str`.
- `backend/app/core/sprak.py` -- `hent_detektor()` (cached singleton), `tell_ord(tekst)`, `avgjor_sprak(tekst, felt)`; constant `MIN_ORD = 30`.
- `backend/app/main.py` -- warm the detector once in the app factory/lifespan.
- `backend/tests/test_tekst.py`, `test_fingeravtrykk.py`, `test_sprak.py` -- cover every matrix row.
- `backend/tests/test_arkitektur.py` -- fail if any module under `backend/app` other than `core/fingeravtrykk.py` imports `hashlib`; ensure `lingua` is allowed in core.

**Acceptance Criteria:**
- Given the backend test suite, when `uv run pytest` runs offline with no `.env` key, then all tests including the new ones pass.
- Given the app starts, when the first request arrives, then the language detector has already been built exactly once (assert via a counter or `functools.cache` info in a test of the factory).

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 27 findings — high 0, medium 0, low 22, false 3, maybe-false 2
- findings:
  - `[low]` `[patch]` Blind: warm-up does not load lingua models — dummy detection added at startup.
  - `[low]` `[patch]` Blind: raw BOM char in source — written as `"﻿"`.
  - `[low]` `[reject]` Blind: `avgjor_sprak` does not canonicalise itself — spec: callers pass canonical text (AD-18, story 1.6 service).
  - `[maybe-false]` `[defer]` Blind: Danish/Swedish vs Bokmål misdetection — checked against the real test pairs in story 1.6 (SM-1 test).
  - `[low]` `[patch]` Blind: `felt: str` — typed `Literal["cv","annonse"]`.
  - `[low]` `[reject]` Blind: hashlib test could pass vacuously — fingeravtrykk.py exists and is tested.
  - `[low]` `[reject]` Blind: lingua test adds little — harmless.
  - `[low]` `[reject]` Blind: fingeravtrykk input canonicality undocumented — AD-18 states callers canonicalise.
  - `[low]` `[reject]` Blind: missing JSON-escape edge tests — JSON encoding guarantees separation.
  - `[low]` `[reject]` Blind: kanoniser exotic whitespace untested — spec defines exact rule.
  - `[low]` `[reject]` Blind: cache_clear in test — rebuild is cheap (0.16 ms).
  - `[low]` `[reject]` Blind: no property-based tests — beyond scope.
  - `[low]` `[reject]` Edge: lone surrogate in fingerprint — inputs come from decoded JSON/UTF-8; unreachable.
  - `[low]` `[reject]` Edge: non-str parts — typed `*deler: str`; internal callers only.
  - `[low]` `[reject]` Edge: invalid felt only fails on error path — now Literal-typed.
  - `[maybe-false]` `[defer]` Edge: Bokmål→Danish — same as above.
  - `[low]` `[reject]` Edge: `\w` counts underscores/digits — negligible.
  - `[low]` `[reject]` Edge: U+2028 etc. not line breaks — AD-18 defines the rule.
  - `[low]` `[reject]` Edge: zero-width chars — AD-18 defines the rule.
  - `[false]` `[reject]` Edge: `_treffer` call argument order — test asserts lingua not forbidden; correct.
  - `[low]` `[reject]` Edge: dynamic import of hashlib — no such code.
  - `[low]` `[reject]` Edge: parallel test flake — tests run serially.
  - `[false]` `[reject]` Edge: concurrent first build — warm-up builds before serving.
  - `[low]` `[patch]` Edge: lazy model loading — same as warm-up patch.
  - `[false]` `[reject]` VerifGap: no gaps found (informational).
  - `[low]` `[reject]` VerifGap other: functools import — stdlib, harmless.
  - Intent audit (descriptive): canonicalisation at the API edge belongs to story 1.6; offline guarantee holds by construction.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: all pass
- `cd frontend && npm run typecheck && npm test` -- expected: unchanged, pass

## Auto Run Result

Status: done

**Summary:** Pure core modules `core/tekst.kanoniser` (AD-18), `core/fingeravtrykk.fingeravtrykk` (only hashlib user), `core/sprak.avgjor_sprak` with one lingua all-languages detector, 30-word rule, nb/nn→nb, en→en, else SPRAK_IKKE_STOTTET; detector warmed in `lag_app()`.

**Files:** `backend/app/core/{tekst,fingeravtrykk,sprak}.py`, `backend/app/main.py`, `backend/pyproject.toml`/`uv.lock` (lingua 2.2.0), `backend/tests/{test_tekst,test_fingeravtrykk,test_sprak,test_arkitektur}.py`.

**Review:** 27 findings; 3 low patches (warm-up detection, BOM escape, Literal felt), 1 deferred (Bokmål vs Danish detection to be checked with real test pairs in 1.6), rest rejected.

**Follow-up review recommended:** false.

**Verification:** pytest all pass; frontend typecheck/vitest/e2e pass.
