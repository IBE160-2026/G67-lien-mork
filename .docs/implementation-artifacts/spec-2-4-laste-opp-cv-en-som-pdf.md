---
title: 'Story 2.4: Laste opp CV-en som PDF'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '2636649db75347708a2b5c842af106917010ed8b'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-2-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/key-analyse-inndata.html'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Students often have their CV as a PDF; they should be able to upload it, see the extracted text and correct it before analysis, with clear messages for non-PDFs, oversized files and scanned PDFs.

**Approach:** Add `POST /api/cv/pdf` (AD-22) with `services/pdf.py` (chunked read, 5 MB cap, `%PDF-` check, ≥20 non-blank chars) and `adapters/pdf.py` (pypdf), and a `file-drop` component on the normal-mode Analyse form that fills the CV field.

## Boundaries & Constraints

**Always:**
- Dependencies `pypdf==7.2.0`, `python-multipart==0.0.34`. Only `adapters/pdf.py` imports `pypdf` (architecture test).
- Route `POST /api/cv/pdf`, multipart field `fil` (`UploadFile`), returns `{"cv": <kanonisk tekst>}` (`CvSvar` in `api/skjema.py`). The route passes the upload stream to `services/pdf.py`; the service reads in chunks (e.g. 64 KiB) into memory, aborting as soon as total > 5 MB (5 × 1024 × 1024) with `AppFeil(PDF_UGYLDIG, felt="pdf")`; requires the first bytes to be `%PDF-` (else `PDF_UGYLDIG`); calls the adapter `les_tekst(bytes) -> str`; canonicalises; fewer than 20 non-whitespace chars → `AppFeil(PDF_UTEN_TEKST, felt="pdf")`. pypdf errors (corrupt/encrypted) → `PDF_UGYLDIG`. The file is never written to disk and never logged (no filename in logs). Missing `fil` → `UGYLDIG_FORESPORSEL`.
- The adapter is built in `main.py` and injected; routes never import adapters.
- Frontend `components/FilSlipp.tsx` (`file-drop`) in the CV field area of the normal-mode form: «Last opp PDF» button + hidden `<input type="file" accept="application/pdf">`, keyboard operable (Enter/Space on the button), drag-and-drop zone with text «Dra filen hit, eller velg den.» and help «Bare PDF, under 5 MB.». After success: CV field filled with the returned text (dispatch `cv_endret`), help text under the CV field «Dette leste vi ut av PDF-en. Rett det som er feil.», and a file row with file name and size (e.g. «cv.pdf · 84 kB») and «Fjern» (clears the file row and the help text, keeps the CV text — the student may edit it). Upload runs through `lib/api.ts` `postPdf(fil)` with `FormData`, relative path.
- Errors: `PDF_UGYLDIG` → «Bare PDF-filer under 5 MB kan lastes opp.» under the file area; `PDF_UTEN_TEKST` → error state card with the scanned-PDF text and action «Lim inn som tekst» which focuses the CV text area. Whatever the student had typed is kept on any failure. A client-side pre-check may reject files > 5 MB or non-PDF MIME early with the same `PDF_UGYLDIG` text (backend still enforces).
- Tests: backend — valid generated PDF (build a tiny PDF with pypdf in the test, or a fixture via the test-set adapter) returns text; `kanttilfeller/pdf-uten-tekst/cv-uten-tekst.pdf` (read via `adapters/testsett.py`) → `PDF_UTEN_TEKST` (if pypdf cannot open the handmade file, it must still map to `PDF_UGYLDIG` or `PDF_UTEN_TEKST` — assert `PDF_UTEN_TEKST` and replace the fixture with a proper blank one-page PDF if needed); non-PDF bytes → `PDF_UGYLDIG`; 5 MB + 1 → `PDF_UGYLDIG` without reading further; log capture shows no extracted text or filename. e2e (demo mode, status routed to normal, `/api/cv/pdf` real backend works in demo too): upload a small PDF via `setInputFiles` → CV field filled + help text + «Fjern»; upload a `.txt` → error text, typed CV kept.

**Never:** No disk writes, no logging of file content/name, no PDF acceptance in `/api/analyse`.

</intent-contract>

## Code Map

- `backend/app/main.py`, `api/avhengigheter.py`, `api/skjema.py`, `core/feilkoder.py` (`PDF_UGYLDIG`, `PDF_UTEN_TEKST` exist).
- `backend/app/adapters/testsett.py` -- add fixture reader for the kanttilfelle PDF (bytes).
- `frontend/components/AnalyseSkjema.tsx`, `TekstFelt.tsx` (from 2.3), `frontend/lib/api.ts`.

## Tasks & Acceptance

**Execution:**
- `backend/app/services/pdf.py`, `adapters/pdf.py`, `api/cv.py`, wiring; `backend/tests/test_pdf.py`; architecture test for pypdf.
- `frontend/components/FilSlipp.tsx`, `AnalyseSkjema.tsx`, `lib/api.ts` (+ unit test of error mapping), `e2e/pdf.spec.ts`.
- `npm run typer`.

**Acceptance Criteria:**
- Given a text PDF, when uploaded, then the CV field shows its text and can be edited before «Analyser».

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 33 findings — high 0, medium 4, low 21, false 3, maybe-false 5
- findings:
  - `[false]` `[reject]` Blind: owner-password AES needs `cryptography` — `cryptography` is already a dependency (story 1.1).
  - `[low]` `[reject]` Blind / Edge: no time/page cap on extraction — local app, 5 MB cap; low.
  - `[maybe-false]` `[reject]` Blind / Intent: global `spool_max_size` change — only multipart route; documented.
  - `[low]` `[patch]` Blind / VerifGap: chunked test does not prove early cutoff — spy asserts the service is never called.
  - `[medium]` `[patch]` Blind / Edge: upload overwrites CV during analysis; Analyser during upload sends old CV — guards both ways.
  - `[low]` `[reject]` Blind: upload replaces existing text without warning — expected behaviour of FR-2.
  - `[medium]` `[patch]` Blind: focus lost after successful upload — focus to «Fjern».
  - `[low]` `[patch]` Blind: no success announcement — live region message.
  - `[low]` `[patch]` Blind: drop outside the zone opens the PDF — window-level prevention.
  - `[low]` `[patch]` Blind / Edge: note outlives the PDF text — cleared when CV becomes empty.
  - `[low]` `[patch]` Blind: stale PDF errors — cleared on CV edit.
  - `[false]` `[reject]` Blind: `%PDF-` must be at the start — AD-22 requires it.
  - `[low]` `[patch]` Blind / Edge: narrow MIME list — x-pdf and acrobat accepted.
  - `[false]` `[reject]` Blind: generated files and lock missing from diff — excluded from review diff only; committed.
  - `[low]` `[patch]` VerifGap: owner-password PDF untested — test added if practical.
  - `[low]` `[defer]` VerifGap: upload blocked during analysis untested — guard implemented; e2e later.
  - `[medium]` `[patch]` Edge: settVerdi during analysis — ignored while running.
  - `[low]` `[patch]` Edge: garbled glyphs pass the 20-char rule — printable count.
  - `[low]` `[patch]` Edge: lone surrogates crash response — encode-safe text.
  - `[low]` `[patch]` Edge: Unicode digits in Content-Length — ASCII digit check.
  - `[low]` `[patch]` Edge: multiple files dropped — rejected with message.
  - `[low]` `[patch]` Edge: «1024 kB» — MB formatting.
  - `[maybe-false]` `[reject]` Intent: >5 MB never exercised in browser e2e — server and unit tests cover it.
  - `[maybe-false]` `[reject]` Intent: browser check on MIME not bytes — server enforces bytes (AD-22).
  - `[low]` `[reject]` Intent: body just over 5 MB fully buffered in memory — bounded by cap; in memory, not disk.
  - `[maybe-false]` `[reject]` Intent: fixture replaced — allowed by its own forventet.md.
  - `[low]` `[reject]` Intent: no mouse-click test — file chooser can't be driven by click in headless; keyboard covered.
  - `[low]` `[reject]` Intent: note wording differs from mockup — epic text wins.
  - remaining low items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

## Auto Run Result

Status: done

**Summary:** `POST /api/cv/pdf` (multipart `fil`) with `services/pdf.py` (chunked read, 5 MB cap, `%PDF-` check, printable-character 20-char rule, encode-safe canonical text) and `adapters/pdf.py` (pypdf, owner-password PDFs readable, pypdf logging off), body cap and in-memory spooling so uploads never touch disk; `FilSlipp` drop zone on the normal-mode form (click, keyboard, drag-and-drop, file row with «Fjern», «Dette leste vi ut av PDF-en. Rett det som er feil.», PDF_UGYLDIG text, PDF_UTEN_TEKST card with «Lim inn som tekst»), guards between upload and analysis, focus and announcements; repaired blank-page fixture.

**Review:** 33 findings; patches listed in the triage log (4 medium). Deferred: e2e for upload blocked during analysis.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots 390/1280 light/dark inspected.
