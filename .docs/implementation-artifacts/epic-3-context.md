# Epic 3 Context: Studenten kan forbedre CV-en og skrive søknadsbrev uten dikting

<!-- Generated from planning artifacts. Regenerate with compile-epic-context if planning docs change. -->

## Goal

After an analysis, the student opens **Forbedre**, picks a skrivemodus (Foreslå or Skriv om) and gets either forbedringsforslag + brevdisposisjon or omskrevne tekster + søknadsbrevutkast. Everything from the language model passes a deterministic sitatkontroll in `core/` before it is shown, keywords that are Ikke funnet become questions (never invented text), and all text can be copied. Both modes work in demomodus for an unchanged CV via recorded answers. The epic is done when SM-2 holds: for all five testpar in both modes, 100 % of sitater are verbatim in the CV and no omskrevet tekst contains an Ikke funnet keyword (measured automatically). This unlocks the user test.

## Stories

- Story 3.1: Sitatkontroll og spørsmål i kjernen
- Story 3.2: Forbedringsforslag og brevdisposisjon (Foreslå)
- Story 3.3: Omskrevet tekst og søknadsbrevutkast (Skriv om)
- Story 3.4: Kopiere, grenser og demolås i trinn 2

## Requirements & Constraints

- **Skrivemodus:** chosen before every generation; Foreslå is preselected. Before the first generation in a session the student is told the CV and annonse are sent to the language model and which provider.
- **Foreslå:** at most 8 forbedringsforslag, each tied to ≥1 nøkkelord and with a sitat; plus a brevdisposisjon (innledning, motivasjon, relevant erfaring, avslutning; erfaringspunkter with sitater).
- **Skriv om:** omskrevet tekst shown beside the sitat it replaces. May contain Treff and Delvis treff (a Delvis treff may be rewritten to the keyword's exact form), never Ikke funnet; violations are discarded in code. Plus a søknadsbrevutkast where each avsnitt shows its sitater and sentences mentioning an Ikke funnet keyword are marked. Neutral, professional tone; no tone choice.
- **Ikke funnet** in both modes → a question «Har du erfaring med …? Legg det i så fall til selv.» with no ready text.
- **Sitatkontroll:** before anything is shown, each sitat must appear verbatim in the CV (whitespace/line-break differences are not deviations). A failure is retried once; failing again tells the student.
- A sitat is required per forslag, omskrevet tekst, erfaringspunkt and avsnitt, **not per sentence** (decided 2026-12-01).
- **Copy:** each forslag, omskrevet tekst, the brevdisposisjon and the søknadsbrevutkast can be copied with one button as plain text without sitat references or markings. Nothing is downloaded as a file.
- **Limits (normal mode only):** max 3 generations per analysis (same annonse + CV) and max 20 language-model calls per hour per user. Not in demomodus.
- **Reliability:** malformed answers retried once then error; no answer within 30 s → error, student can retry; trinn 2 shows progress.
- Output text in the CV's/annonse's language; UI in Norwegian bokmål. Tests run without network or API key using recorded answers / fake client.
- **Demomodus:** both modes work for each of the five testpar, but trinn 2 only for an unchanged CV.

## Technical Decisions

- **Language-model port** has `hent_nokkelord`, `generer(skrivemodus, cv, annonse, klassifiserte_nokkelord) -> Trinn2Svar` (everything for the mode in **one** call) and `har_svar(skrivemodus, annonse, cv) -> bool`. `AnthropicKlient`: `claude-haiku-5-5`, `client.messages.parse(output_format=<Pydantic-modell>)`, read `parsed_output`; `stop_reason` `refusal`, `max_tokens`, `model_context_window_exceeded` = malformed answer. Client `timeout=30`, `max_retries=0`. `effort`/`max_tokens` are adapter constants: `low` and 16 000 for `generer`. `har_svar` always `True` in `AnthropicKlient`; in `DemoKlient` it says whether recorded trinn 2 answers exist for the unchanged CV and feeds `trinn2_tilgjengelig` in the analysis response. Only the adapter imports `anthropic`; the model name lives in `config.py` and is exposed by `GET /api/status`.
- **Prompts** are Python modules in `adapters/sprakmodell/prompter/` under `PROMPT_VERSJON`. They ask for verbatim CV sitater, no new experience, in the CV/annonse language, and must **not** ask for Ikke funnet questions (core makes those).
- **Contract `POST /api/forbedre`:** body `{cv, annonse, nokkelord, nokkelord_token, skrivemodus}` with `skrivemodus` `"foresla"` | `"skriv_om"`. Never accepts klassifisering, score or sitater from the client; invalid token → `NOKKELORD_UGYLDIG`. Service runs the same pipeline as analysis (kanoniser → limits → språk → keywords via token → klassifisering → score), then `reserver_generering`, then `generer` once per generation.
- **Retry budget:** max 2 port calls per generation, shared between malformed answers and failed sitatkontroll; the loop is the single helper in `services/` already used by analysis. `TIDSAVBRUDD` is never retried. When exhausted, return the last error code (`UGYLDIG_SVAR` or `SITATKONTROLL_FEILET`).
- **Limits:** `Grenser.reserver_generering(fingeravtrykk("grense", annonse, cv))` reserves one of 3 before the first call and is **not** refunded on failure; raises `GRENSE_TRINN2`. Every model call (including retries) also reserves via `reserver_kall` (`GRENSE_TIME`). `IngenGrenser` in demomodus.
- **No-dikting in core (`core/sitatkontroll.py`):** every sitat must be verbatim in the canonical CV (whitespace/newlines normalised); forslag and omskrevet tekst mentioning an Ikke funnet keyword (by the Treff rule) are discarded; each søknadsbrev sentence mentioning one gets `markert_nokkelord` instead. `core/sporsmal.py` deterministically creates one `{type: "sporsmal", nokkelord_indeks}` per Ikke funnet keyword, no sitat, no LLM text; the frontend renders the question text from `meldinger.ts` in the CV's language.
- **Pydantic shapes** (in `api/skjema.py`) require ≥1 sitat per forbedringsforslag, omskrevet tekst, erfaringspunkt and avsnitt; søknadsbrevutkast is `avsnitt[].setninger[]`. Keyword identity is `indeks`; sitater use the `Sitat {deler: [{tekst, uthevet}]}` segment form.
- **Fingerprints:** recorded answers keyed by `fingeravtrykk("generer", PROMPT_VERSJON, skrivemodus, annonse, cv)`; files at `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json` in the port's Pydantic shape, produced by `backend/scripts/spill_inn.py`. Both Foreslå and Skriv om must be recorded for all five testpar. Only `adapters/testsett.py` reads `.docs/testdata/`.
- **Session state:** `AnalyseKontekst` reducer actions `trinn2_fullfort` (stores trinn 2 answer) and `ki_info_bekreftet` (KI info shown once per session); `cv_endret`/`annonse_endret` clear trinn 2 answers. No browser storage for the session.
- Errors use the standard `{"feil": [{kode, felt, detaljer}]}` contract; every new code needs a text in `meldinger.ts`. Regenerate TS types with `npm run typer`.

## UX & Interaction Patterns

**Layout (key-forbedre mockup):** `h1` «Forbedre CV og brev», lead line with stillingstittel/employer. Card 1: fieldset legend «Skrivemodus», two radio options side by side (stacked on mobile), then a row with note «Du kan bytte før hver generering.» and primary button «Lag forslag». Result cards follow, each with `h2` + «✦ KI» pill (+ «Kopier» in the header for letter cards):
- Foreslå: «Forslag til CV-en» (two-column cards: status badge, keyword `h3`, sitat with `<mark>` on the hit, advice, «Kopier»); «Spørsmål om det som mangler» (Ikke funnet cards with the question; **no «Kopier»** – the mockup's copy button there is removed); «Brevdisposisjon» (ordered list, each item with «Bygger på: «…»»).
- Skriv om: «Omskrevne tekster» (før/etter cards: keyword `h3`, «Fra CV-en» sitat beside «Omskrevet» text with «Kopier», stacked on mobile; copy only the rewritten text); «Utkast til søknadsbrev» (paragraphs each followed by «Bygger på: …»; marked sentence on `partial` surface with ⚠).
- Mobile: KI info appears as an info state card below the mode card.

**Exact strings:**
- Mode options: «Foreslå: du får råd og skriver selv» / «Skriv om: du får tekst du kan bruke» (EXPERIENCE; mockup shows longer descriptions «Du får råd om hva du kan endre i CV-en, med sitat fra CV-en.» / «Du får omskrevne tekster ved siden av originalen, og et utkast til søknadsbrev.»).
- KI info: «Før vi lager noe: CV-en og stillingsannonsen din sendes til språkmodellen Claude Haiku 5.5 fra Anthropic. Det skjer bare når du ber om forslag eller tekst. Vi skriver aldri inn erfaring som ikke står i CV-en.» Button «Forstått, lag forslag». Model name comes from `GET /api/status`. Demo variant: «Ingenting sendes i demomodus.»
- Question: «Har du erfaring med {nøkkelord}? Legg det i så fall til selv.»
- Marked sentence: «Denne setningen nevner «{nøkkelord}», som ikke står i CV-en. Behold den bare hvis det stemmer.»
- Copy: «Kopier» → «Kopiert» for 2 s, announced via `aria-live`.
- Limit (trinn 2): «Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.» «Lag forslag» is disabled with this explanation (not just grey), and no call is made.
- `SITATKONTROLL_FEILET`: «Vi klarte ikke å lage tekst som holder seg til CV-en din. Prøv igjen.»
- Demo lock: Forbedre locked for a changed CV (driven only by `trinn2_tilgjengelig`), with explanation and link «Bruk opprinnelig CV». The planning docs do not give the exact explanation wording.
- Progress: «Lager forslag»; no text is shown before sitatkontroll completes.

Forbedre is a subpage of Analyse (nav keeps «Analyse» active; mobile pill «Trinn 2 · Forbedre»). One primary button per screen; `lang="en"` on English content; keyboard/focus rules as elsewhere.

## Cross-Story Dependencies

- 3.1 (core sitatkontroll, sporsmal, Pydantic models) is the foundation for 3.2 and 3.3.
- 3.2 builds the route, service, `generer` adapter, retry helper reuse, the Forbedre screen and Foreslå recordings. 3.3 adds Skriv om on the same path. 3.4 adds copy, `GRENSE_TRINN2` UI, the demo lock and the SM-2 test over all recordings.
- Depends on Epic 1 (core klassifisering, `kanoniser`/`fingeravtrykk`, `AnalyseKontekst`, `trinn2_tilgjengelig`, error catalogue, testsett adapter) and Epic 2 (`AnthropicKlient`, `PROMPT_VERSJON`, `spill_inn.py`, shared retry helper, `MinneGrenser`).
- Epic 4's «Lagre» re-runs sitatkontroll on trinn 2 text, so the Trinn2Svar shape must be reusable there.
