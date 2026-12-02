# Epic 2 Context: Studenten kan analysere sin egen CV mot en ekte stillingsannonse

<!-- Generated from planning artifacts. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Move from demo-only analysis to real analysis in normal mode: the student pastes a job ad and a CV (or uploads the CV as PDF), the app checks content limits and language in code, fetches real keywords from Claude using only the job ad, and reuses the Epic 1 core and result page. Errors are clear, input is never lost, and rate limits keep usage within the Anthropic budget.

## Stories

- Story 2.1: Ekte nøkkelord fra Claude
- Story 2.2: Spille inn ekte svar for testsettet
- Story 2.3: Lime inn egne tekster
- Story 2.4: Laste opp CV-en som PDF
- Story 2.5: Grenser mot misbruk

## Requirements & Constraints

- **Job ad input:** you can't start an analysis when a field is empty or contains only whitespace or newlines. Job ads over 15 000 characters are rejected (`ANNONSE_FOR_LANG`). Content limits (empty, 15 000 chars, 5 MB) are checked in services/`core`, never with Pydantic length constraints.
- **CV input:** the student can paste text or upload a PDF. Text extracted from a PDF is shown, and can be edited, before the analysis runs. Only PDF files are accepted, and only up to 5 MB. A PDF with no readable text tells the student to paste the text instead.
- **Language check:** done in code, with no LLM call and no API key needed. It runs before any model call. Different languages give `SPRAK_ULIKT` (`detaljer: {cv, annonse}`). A language other than Norwegian or English gives `SPRAK_IKKE_STOTTET`. Fewer than 30 words gives `SPRAK_FOR_KORT`. The check uses the main language of the text, so English technical terms in a Norwegian CV still count as Norwegian. Both texts are kept after an error.
- **Keyword extraction:** asks for 10–15 keywords in the job ad's language. Each is 1–3 words, in base form as it would appear in a CV. Soft skills are included only as short words, never vague phrases. The job title is also returned. Answers that break this form count as answers without the expected form. Duplicates are removed with the Treff rule before indices are assigned. 1–9 keywords give `merknader: ["FA_NOKKELORD"]`; 0 gives `INGEN_NOKKELORD`. **Only the job ad is sent to the model. The CV never leaves the app in step 1.** A spy-port test checks that the CV is never passed to `hent_nokkelord`.
- **Unusable answers:** an answer without the expected form is retried once. If it fails again, the student gets `UGYLDIG_SVAR`, and a half-finished score is never shown.
- **Timeout:** 30 s gives `TIDSAVBRUDD` with no retry. The student can try again.
- **Response time:** step 1 should finish within 15 s in normal mode and within 2 s in demo mode.
- **Abuse limits:** at most 20 LLM calls per hour per client in normal mode. Call 21 is rejected with `GRENSE_TIME` (HTTP 429) without calling the model, and an automated test must cover this. Demo mode has no limits.
- **Demo mode:** posting your own texts to `/api/analyse` gives `BARE_TESTPAR`.
- **Error contract:** every error has the shape `{"feil": [{"kode", "felt", "detaljer"}]}`, where `felt` is one of `annonse`, `cv`, `pdf` or `null`. Codes and HTTP statuses live only in `core/feilkoder.py`: `TOM_TEKST` 400, `ANNONSE_FOR_LANG` 400, `PDF_UGYLDIG` 400, `PDF_UTEN_TEKST` 422, `SPRAK_*` 422, `INGEN_NOKKELORD` 422, `BARE_TESTPAR` 422, `GRENSE_TIME` 429, `TIDSAVBRUDD` 504, `UGYLDIG_SVAR` 502. The backend never sends message text; all Norwegian strings live in `frontend/lib/meldinger.ts`.
- **Logging:** PDFs, CVs, job ads and keywords are never logged.

## Technical Decisions

- **AD-6, LLM port:**
  - `AnthropicKlient` uses `claude-haiku-5-5`, called as `client.messages.parse(output_format=NokkelordSvar)`, and reads `parsed_output`. The client is created with `timeout=30` and `max_retries=0`.
  - `output_config.effort` and `max_tokens` are constants in the adapter. Start values for `hent_nokkelord` are `low` and 4 000; Haiku 5.5 thinks by default, and thinking counts toward `max_tokens`.
  - A `stop_reason` of `refusal`, `max_tokens` or `model_context_window_exceeded` counts as an answer without the expected form.
  - Only the LLM adapter imports `anthropic`, and an architecture test enforces this. The model name lives only in `config.py` and is returned by `GET /api/status`.
- **AD-20, retry budget:** each analysis gets at most 2 calls to the port. The retry loop lives in one shared helper in `services/`, which `forbedre` will reuse later. `TIDSAVBRUDD` is never retried. When the budget is used up, the code for the last failure is returned.
- **AD-21, analysis order:** `kanoniser` → content limits → language check of both texts → reuse keywords (valid token) or `reserver_kall` + `hent_nokkelord` → classification → score → change.
- **AD-8, recording:**
  - Prompt templates are Python modules in `adapters/sprakmodell/prompter/` with the constant `PROMPT_VERSJON`.
  - `backend/scripts/spill_inn.py` runs `AnthropicKlient` over the 5 test pairs. It writes `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json` in the port's Pydantic shape, which is the shape `DemoKlient` reads, and replaces the hand-written answers from story 1.5.
  - The key is `fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse)`.
  - Only `adapters/testsett.py` reads `.docs/testdata/`.
  - When a prompt template changes, bump the version and record the answers again.
  - The recorded answers must still give at least 4 of 5 gaps per test pair, with at most 1 false gap.
- **AD-10, limits:**
  - `services/grenser.py` defines the port `Grenser`, which has `reserver_kall(klient_id)`.
  - `MinneGrenser` uses a 60-minute sliding window, and the check-and-increment is atomic under one `threading.Lock`. `IngenGrenser` is a no-op used in demo mode; the selection happens at startup, so the limit code never knows the mode.
  - `klient_id` is `request.client.host`, read in a single dependency. Forwarding headers are never read.
  - Every model call reserves a slot before it runs, retries included.
  - Counters store no text and reset when the app restarts.
- **AD-14, startup:** in normal mode the app refuses to start without `ANTHROPIC_API_KEY`, a valid Fernet `ENCRYPTION_KEY`, and a `JWT_SECRET` of at least 32 characters. `config.py` treats an empty value as missing. `DEMO_MODE` is read only in `config.py`.
- **AD-22, PDF:**
  - `POST /api/cv/pdf` (multipart, field `fil`) is the only place a PDF is accepted. `python-multipart` must be in the dependencies.
  - `services/pdf.py` reads the file in chunks, aborts over 5 MB, and requires the `%PDF-` prefix (otherwise `PDF_UGYLDIG`). It then calls `adapters/pdf.py`, which uses pypdf.
  - The response is `{"cv": <kanonisk tekst>}`. Fewer than 20 non-blank characters gives `PDF_UTEN_TEKST`.
  - The file is never written to disk and never logged.
  - `/api/analyse` accepts text only.
- **Tests:** all tests run with a fake client, no API key and no network.

## UX & Interaction Patterns

Analyse input screen (normal mode). The heading is «Analyse».

**Field labels:** «Stillingsannonse», «CV». Labels are always visible.

**Help texts:**
- Job ad field: «Lim inn hele annonsen.» plus a counter, «N / 15 000 tegn».
- CV field (mockup): «Lim inn CV-en som tekst, eller last opp en PDF.»
- File drop: «Bare PDF, under 5 MB.» The mockup adds «Dra filen hit, eller velg den.» and the buttons «Last opp PDF» / «Velg fil».
- After upload: «Dette leste vi ut av PDF-en. Rett det som er feil.» The epic uses this text; the mockup's variant «Teksten er lest ut av PDF-en. Du kan rette den før du analyserer.» does not win.
- The file name and size are shown with «Fjern».

**File drop interaction:** works by click, keyboard (Enter/Space) and drag-and-drop. A failed upload keeps whatever text is already there.

**Error texts:**

| Code | Text |
|---|---|
| `TOM_TEKST` (annonse) | «Lim inn stillingsannonsen først.» |
| `TOM_TEKST` (cv) | «Legg inn CV-en din først, som tekst eller PDF.» |
| `ANNONSE_FOR_LANG` | «Annonsen er for lang (over 15 000 tegn). Korte den ned til kravene og det du skal gjøre.» |
| `PDF_UGYLDIG` | «Bare PDF-filer under 5 MB kan lastes opp.» |
| `PDF_UTEN_TEKST` | «Fant ingen tekst i PDF-en. Den ser ut som et skannet bilde. Lim inn CV-en som tekst i stedet.» Action: «Lim inn som tekst» |
| `SPRAK_ULIKT` | «CV-en er på norsk, og annonsen er på engelsk. Seksti-sju sammenligner bare tekster på samme språk. Lim inn CV-en på engelsk, eller velg en norsk annonse.» The languages are filled in from `detaljer`. |
| `SPRAK_IKKE_STOTTET` | «Annonsen ser ut til å være på et språk vi ikke støtter. Seksti-sju støtter norsk og engelsk.» |
| `SPRAK_FOR_KORT` | «Teksten er for kort til at vi kan se hvilket språk den er på. Skriv minst 30 ord.» |
| `FA_NOKKELORD` | «Annonsen har få konkrete krav. Her er de vi fant.» |
| `INGEN_NOKKELORD` | «Vi fant ingen nøkkelord i annonsen, så det vises ingen score. Sjekk at du har limt inn hele annonsen.» |
| `TIDSAVBRUDD` | «Svaret tok for lang tid. Ingenting er lagret. Prøv igjen.» Button: «Prøv igjen» |
| `UGYLDIG_SVAR` | «Vi fikk ikke et svar vi kan bruke. Prøv igjen om litt.» |
| `GRENSE_TIME` | «Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen.» |
| `BARE_TESTPAR` | «I demomodus kan du bare analysere testparene. Velg et av dem.» |

**Form errors:** shown under the field with an icon and text. When there is more than one error, a summary appears at the top, and focus moves to the first error.

**«Analyser» button:**
- It is never silently disabled; pressing it on an empty form shows the errors.
- While running it shows «Analyserer…» and can't be pressed twice.
- When the limit is reached it is disabled with a visible explanation.

**Progress:** the progress card shows «Leser CV-en», «Henter nøkkelord fra annonsen» (✦ KI) and «Regner ut score». Show a hint that it can take up to 15 s in normal mode. Input is always kept after an error.

**Edge cases in `.docs/testdata/kanttilfeller/`** (each must work in demo mode without a key):

| Folder | Files | Expected |
|---|---|---|
| `ulikt-sprak/` | `cv-norsk.md` + `stillingsannonse-engelsk.md` | `SPRAK_ULIKT` with no LLM call |
| `tredje-sprak/` | `cv-norsk.md` + `stillingsannonse-tysk.md` | `SPRAK_IKKE_STOTTET` |
| `kort-tekst/` | `cv-norsk.md` + `stillingsannonse-kort.md` (14 words) | `SPRAK_FOR_KORT` |
| `pdf-uten-tekst/` | `cv-uten-tekst.pdf`, a blank page with no text layer | `PDF_UTEN_TEKST`. If pypdf can't open the hand-made PDF, replace it with an exported blank page. |

## Cross-Story Dependencies

- Builds on Epic 1: the core (`kanoniser`, `fingeravtrykk`, language check, classification and score), the analysis API from 1.6, the result page from 1.8, `DemoKlient` and `adapters/testsett.py`.
- 2.2 depends on 2.1 (`AnthropicKlient`, the prompt template, `PROMPT_VERSJON`) and replaces the recorded answers from 1.5.
- 2.3 and 2.4 share the Analyse form. The PDF upload in 2.4 fills the CV field from 2.3.
- 2.5 hooks `reserver_kall` into the 2.1 call path, and every retry counts.
- The retry helper from 2.1 and the limits from 2.5 are reused by Epic 3. Epic 3 adds `reserver_generering` / `GRENSE_TRINN2`.
- New error codes go into `core/feilkoder.py` and `meldinger.ts` in the same commit.
