# Epic 1 Context: Sensor og student kan analysere et testpar i demomodus

<!-- Generated from planning artifacts. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Deliver a locally runnable app (one command, no API keys) where a grader or student picks one of five test pairs in demo mode and gets a deterministic, explainable analysis: score, per-keyword classification with CV quotes, gap analysis and «Slik regnes scoren», and can edit the CV and re-analyse against the same keywords. The epic lays the whole foundation: project scaffold, app frame (top bar, menu, theme, demo banner), the pure deterministic core, error catalogue, test-set adapter and hand-written pre-recorded keywords. Done when gap detection on the test set (≥4 of 5 expected gaps per pair, ≤1 false gap), runnability by an outsider via README, and score-rule unit tests all pass.

## Stories

- Story 1.1: Starte appen med én kommando
- Story 1.2: Appens ramme med navigasjon, tema og demobanner
- Story 1.3: Kanonisk tekst, fingeravtrykk og språkkontroll
- Story 1.4: Klassifisering, score og gapanalyse i kjernen
- Story 1.5: Testsettet og ferdiginnspilte nøkkelord
- Story 1.6: Analyse-API-et
- Story 1.7: Velge testpar og se fremdrift
- Story 1.8: Resultatsiden
- Story 1.9: Endre CV-en og analysere på nytt
- Story 1.10: «Slik regnes scoren»
- Story 1.11: README og sensortest

## Requirements & Constraints

- **Language check in code, no LLM:** `nb` (bokmål and nynorsk) or `en`; other language → `SPRAK_IKKE_STOTTET`; <30 words → `SPRAK_FOR_KORT`; CV/ad mismatch → `SPRAK_ULIKT` (`detaljer: {cv, annonse}`), no keywords fetched. English tech terms in a Norwegian CV stay `nb`.
- **Keywords:** 10–15 per ad, 1–3 words, base form. 1–9 → result with `merknader: ["FA_NOKKELORD"]`; 0 → `INGEN_NOKKELORD`, no score/ring. Only the ad is ever sent to the keyword port; the CV never leaves the app in step 1 (tested with a spy port).
- **Classification (Treff / Delvis treff / Ikke funnet)** in code, deterministic. Treff = whole word, case-insensitive, or simple inflection of same stem; for Norwegian keywords ≥5 letters also as first or last part of a compound. Delvis treff only via the synonym list (same language). Required unit-test table:

| Nøkkelord | CV-tekst | Result |
|---|---|---|
| prosjekt | «ledet prosjektet» | Treff |
| prosjektledelse | «prosjektlederen» | Ikke funnet (different word) |
| R | «Power BI, Excel» | Ikke funnet |
| R | «analyse i R og Python» | Treff |
| SQL | «sql-databaser» | Treff (punctuation separates) |
| matematikk | «matematikkdidaktikk» | Treff (nb ≥5, first part) |
| pårørende | «pårørendesamtaler» | Treff |
| design | «redesign» | Ikke funnet (en/short: whole word only) |
| Excel | «EXCEL» | Treff |
| Microsoft Excel | «Excel» | Delvis treff only if pair is in synonym list, else Ikke funnet |
| JavaScript | «JS» | Delvis treff (synonym list) |

- **Score** = (Treff + 0.5 × Delvis treff) ÷ antall nøkkelord × 100, integer 0–100, half rounds up. 12 keywords, 7 Treff, 1 Delvis → 63. Test edge cases: no Delvis treff, only Delvis treff, half rounding. Never computed by the LLM or the frontend.
- **Explanation:** quote = whole sentence (or whole line in lists/tables) where the keyword/synonym first appears, hit word highlighted; Delvis treff also shows the synonym; Ikke funnet shows fixed text. Gaps listed in keyword-list order.
- **Re-analyse:** keywords reused while the ad is unchanged in the session; nothing stored server-side; page reload ends the session silently.
- **Demo:** same result every time, <2 s response; unknown ad → `BARE_TESTPAR`. Test pairs: `01-okonomi`, `02-informatikk` (en), `03-sykepleie`, `04-ingenior` (en), `05-laerer`.
- **NFRs:** no personal data in logs (only route, method, status, duration, error code; tested by grepping a CV sentence); keys only in `.env` (in `.gitignore` with `*.db`); UI in Norwegian bokmål, keywords/quotes in source language with `lang="en"` when English; keyboard-only usable, body text ≥4.5:1, status never colour-only; no horizontal scroll at 375 px, 200 % zoom OK.

## Technical Decisions

- **Stack:** `npx create-next-app@16.4.6 frontend --yes` (App Router, TS, Tailwind 4), `cacheComponents: false`, `typescript` pinned 5.9.3; backend uv project, Python 3.12, FastAPI. Root `package.json`: `npm run dev` (concurrently), `npm run typer`, `engines: node >= 20.9`. `next.config.ts` rewrites `/api/*` to FastAPI with `experimental.proxyTimeout: 90_000`; API called only from client components with relative paths.
- **Hexagonal layers:** `api/` → `services/` → `core/`; adapters implement ports. `core/` is pure (no network/DB/files/clock; allowed: `lingua`, `core/synonymer.json` via `importlib.resources`); `api/` never imports `adapters/`; `main.py` builds everything on `app.state`, routes get it via `api/avhengigheter.py`. An `ast`-based pytest enforces imports. All business logic in `core/`; frontend never computes, searches text or highlights.
- **Core modules:** `tekst.kanoniser` (NFC, `\n`, strip BOM/NUL, trailing line whitespace, leading/trailing blank lines) applied to all incoming text; `fingeravtrykk.fingeravtrykk(*deler)` = SHA-256 of compact JSON list, the only `hashlib` user; keyword key `fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse)`. `sprak.py` builds one `lingua` detector with all languages at startup. `klassifisering.py` also has `samme_nokkelord(a, b, sprak, med_synonymer)` (symmetric, no compound rule). Synonyms only in `core/synonymer.json` (`{"nb": [[a,b]…], "en": […]}`), tested against `.docs/testdata/synonymliste.md`.
- **Port & demo:** `adapters/sprakmodell/port.py` with `hent_nokkelord(annonse) -> NokkelordSvar {stillingstittel, nokkelord}`, `generer`, `har_svar`. `DemoKlient` (returns `har_svar=false` until step-2 recordings exist). `DEMO_MODE` read only in `config.py` (sole env reader); mode switch = adapter swap, no `if DEMO_MODE` elsewhere. `GET /api/status` → `{demomodus, prompt_versjon, modell}` is the frontend's only mode source.
- **Test set:** `adapters/testsett.py` is the sole reader of `.docs/testdata/`; each pair gets `testpar.json {id, fagfelt, stillingstittel, sprak}`. Epic 1 keywords hand-written from the fasit into `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json` (replaced in Epic 2). `GET /api/demo/testpar` → `[{id, fagfelt, stillingstittel, sprak, cv, annonse}]`, never fasit; `IKKE_FUNNET` outside demo. No route accepts `testpar_id`.
- **Analysis contract:** `POST /api/analyse {cv, annonse, nokkelord?, nokkelord_token?, forrige_cv?}`; order kanoniser → limits → language both texts → reuse keywords (valid token) or fetch → classify → score → endring. Returns `AnalyseResultat {cv, annonse, sprak, stillingstittel, nokkelord: [{indeks, tekst, klassifisering, sitat, synonym, annonse_sitat}], score, fordeling {treff, delvis_treff, ikke_funnet}, gap: [indeks], merknader, nokkelord_token, nokkelord_gjenbrukt, trinn2_tilgjengelig, endring {forrige_score, ny_score, endrede: [{indeks, fra, til}]}}`. `Sitat = {deler: [{tekst, uthevet}]}` (segments, never offsets). Keyword identity = `indeks`. Values: `treff`, `delvis_treff`, `ikke_funnet`.
- **Token:** `nokkelord_token` = HMAC-SHA256 (`JWT_SECRET`) over keyword fingerprint + exact list, created/checked only in `services/analyse.py`; invalid → fresh keywords.
- **Errors:** always `{"feil": [{kode, felt, detaljer}]}`; codes + HTTP status only in `core/feilkoder.py` (`StrEnum`, e.g. `TOM_TEKST` 400, `SPRAK_ULIKT`/`SPRAK_IKKE_STOTTET`/`SPRAK_FOR_KORT`/`INGEN_NOKKELORD`/`BARE_TESTPAR` 422, `IKKE_FUNNET` 404, `UGYLDIG_FORESPORSEL` 400, `INTERN_FEIL` 500). Handlers for validation errors and unknown exceptions, never echoing input. Backend never sends message text; `frontend/lib/meldinger.ts` maps every code, enforced by a test.
- **Types:** Pydantic in `api/skjema.py` is the source; `frontend/lib/api-typer.ts` generated with `openapi-typescript`, never hand-edited.
- **Frontend state:** session only in `AnalyseKontekst` (root layout, one `useReducer`, actions incl. `analyse_fullfort`, `cv_endret`, `annonse_endret`, `nullstill`; `annonse_endret` clears token). No browser storage except theme in `localStorage`. No component library; tokens as CSS variables in Tailwind 4.
- **Startup:** `.env.example` has `DEMO_MODE=true`, empty secrets; demo creates temp keys and a fresh `demo.db`; normal mode refuses to start without valid keys. `.gitattributes`: `.docs/testdata/** text eol=lf`.

## UX & Interaction Patterns

- **Design tokens (light / dark):** canvas `#EEF2FF`/`#11132A`, surface `#FFFFFF`/`#1B1E3F`, ink `#1B1F3B`/`#EEF0FF`, ink-muted `#4B5075`/`#B4B9E6`, line `#D5DBF7`/`#323761` (decorative only), line-strong `#7A80AD`/`#6A71AD` (all control borders), accent `#3A3FD6`/`#A9ADFF`, on-accent `#FFFFFF`/`#1B1E3F`, hit `#0B5D36` on `#D9F5E5` / `#8CEBB4` on `#12382A`, partial `#6B3F00` on `#FFECCB` / `#FFD488` on `#3E2C0C`, gap `#A1172B` on `#FFE0E4` / `#FFA3B0` on `#431A25`. Status colours only for status + demo banner.
- **Typography:** `system-ui` stack, no web fonts, rem units. wordmark 21/900; display 34/900 (mobile 26); heading 26/900; group-title 20/900; item-title 17/900; body 16/500; lead 16/600; quote 14/500; note 13/600; status-label 12/800; pill-label 12/900; stat-number 40/900 (mobile 32); ring-number 54/900; button 16/800; mono 13 (formula). Body never <14 px.
- **Spacing/shape:** scale 4/6/10/12/16/20/28/32 px; page max 940 px, pad 28 px (12 px mobile); tap ≥44 px, buttons 48 px. Radii: card 24, xl 20 (state cards), lg 18 (tiles), md 16 (keyword items, inputs), sm 12, full (buttons, pills, badges). Flat: 2 px borders, no shadows/gradients. Breakpoint: container width 700 px (below: one column).
- **Frame:** demo banner above top bar on every screen, not dismissible: «Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.» Top bar: «Seksti-sju» wordmark, context pill, Analyse link (desktop), «Meny». Menu panel: «Slik regnes scoren», group «Utseende» (Følg enheten, Lys, Mørk), Enter/Space opens, Esc closes and returns focus; no focus trap. No bottom tab bar in Epic 1 (arrives in 4.1). Skip link «Hopp til innhold», 3 px accent focus ring, focus to `h1` on navigation, one `h1` per screen.
- **Demo screen:** five cards (fagfelt, stillingstittel, språk) replace inputs. Own text in demo: «I demomodus kan du bare analysere testparene. Velg et av dem.»
- **Progress card:** «Leser CV-en», «Henter nøkkelord fra annonsen» (✦ KI), «Regner ut score» (Kode), timed in frontend; button «Analyserer…», no double submit; on done focus + `aria-live="polite"` to heading «Slik treffer CV-en din annonsen».
- **Result page:** ring 180 px/23 px thick (hit + partial segments, 2 px surface gap), number + «av 100», alt «Score 58 av 100»; three tiles always in a row: «✓ Treff», «◐ Delvis treff», «✕ Ikke funnet». `details/summary` group cards open by default, empty groups hidden, title «Treff · 7»; keyword items 2 columns ≥700 px. Status badges always icon + text. Quote in «», hit word in `<mark>` weight 900 + 2 px underline, no colour, `overflow-wrap: anywhere`. Ikke funnet text: «Verken nøkkelordet eller noe synonym står i CV-en». Pills: dashed «✦ KI» by keywords (alt «Laget av språkmodellen (KI)»), solid «Kode» by score/tiles (alt «Regnet ut av vanlig kode»); no explanation box. Gap card: numbered list with ad excerpt, «Kopier gapanalysen» → «Kopiert» 2 s (`aria-live`), plain text. No gaps: «✓ Ingen gap. Alle nøkkelordene fra stillingsannonsen er funnet i CV-en». Actions: «Endre CV og analyser på nytt» (primary), «Forbedre CV og brev», link «Slik regnes scoren».
- **Re-analyse:** «Samme nøkkelord som sist»; delta card «Forrige analyse 58 → Ny analyse 65, ↑ 7 poeng» plus changed keywords, numbers from `endring`.
- **Error messages (meldinger.ts):** `INGEN_NOKKELORD` «Vi fant ingen nøkkelord i annonsen, så det vises ingen score. Sjekk at du har limt inn hele annonsen.»; `FA_NOKKELORD` «Annonsen har få konkrete krav. Her er de vi fant.»; `SPRAK_ULIKT` «CV-en er på norsk, og annonsen er på engelsk. Seksti-sju sammenligner bare tekster på samme språk. Lim inn CV-en på engelsk, eller velg en norsk annonse.» (languages filled from `detaljer`); `SPRAK_IKKE_STOTTET` «Annonsen ser ut til å være på et språk vi ikke støtter. Seksti-sju støtter norsk og engelsk.»; `SPRAK_FOR_KORT` «Teksten er for kort til at vi kan se hvilket språk den er på. Skriv minst 30 ord.»; `TOM_TEKST` «Lim inn stillingsannonsen først.» / «Legg inn CV-en din først, som tekst eller PDF.». Error state card: ✕, text, one action («Prøv igjen»), inputs kept. Tone: du-form, short, no exclamation marks.
- **«Slik regnes scoren»:** the three classifications, formula (mono), worked example, explicit that the score is the tool's own rule and real ATSs differ and are not public; explains KI and Kode pills; back keeps the session.

## Cross-Story Dependencies

- 1.1 (scaffold, error contract, `meldinger.ts`, `/api/status`) precedes everything; 1.2 frame needs `/api/status`.
- 1.3 → 1.4 → 1.6: kanoniser/fingeravtrykk/språk feed classification and the analysis service; 1.5 (port, `DemoKlient`, recordings, `/api/demo/testpar`) is required by 1.6 and 1.7.
- 1.6 generates `api-typer.ts` used by 1.7–1.9. 1.7 builds a minimal Resultat route that 1.8 completes; 1.9 relies on token + `forrige_cv`/`endring` from 1.6. 1.10 adds nav links in top bar, menu and Resultat. 1.11 needs all others.
- Later epics: Epic 2 replaces hand-written keywords with real recordings and adds input fields/PDF; Epic 3 uses `trinn2_tilgjengelig`/`har_svar`; Epic 4 adds bottom tab bar and further nav links.
