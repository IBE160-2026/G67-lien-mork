---
name: 'Seksti-sju'
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'Porter og adaptere (heksagonal) med ren kjerne'
scope: 'Hele v1 av Seksti-sju: trinn 1–3 og demomodus, slik PRD (final 2026-11-25) og UX (2026-11-25) beskriver dem'
status: final
created: '2026-11-29'
updated: '2026-12-01'
binds: [FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-25, FR-26, FR-27, FR-28, NFR-1, NFR-2, NFR-3, NFR-4, NFR-5, NFR-6, NFR-7, NFR-8, NFR-9, NFR-10, NFR-11, NFR-12]
sources:
  - ../../prds/prd-Seksti-sju-2026-11-02/prd.md
  - ../../ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md
  - ../../ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md
  - ../technology.md
companions: []
---

# Arkitektur-spine — Seksti-sju

Begrepene følger PRD §3 nøyaktig. Krav vises til med id (FR-, NFR-, SM-, UJ-) og gjentas ikke. Begrunnelsene for valgene står i `.memlog.md` i samme mappe.

## Design Paradigm

**Porter og adaptere (heksagonal).** En ren kjerne gjør all regning uten I/O. Adaptere snakker med omverdenen og kan byttes ut; demomodus er ett slikt bytte. Frontend er et tynt visningslag.

| Lag | Katalog | Ansvar |
| --- | --- | --- |
| Visning | `frontend/` | Next.js-sider og komponenter. Viser data fra API-et, eier norske meldingstekster og økt-tilstand i nettleserens minne. Regner aldri. |
| API | `backend/app/api/` | FastAPI-ruter og Pydantic-skjema. Kanoniserer tekst, kaller én service, oversetter feil til feilkontrakten. Ingen forretningslogikk. |
| Services | `backend/app/services/` | Ett brukstilfelle per funksjon (analyse, forbedre, pdf, konto, historikk, grenser). Setter sammen kjerne og porter, håndhever grenser og nye forsøk. |
| Kjerne | `backend/app/core/` | Ren Python: tekst, fingeravtrykk, språk, klassifisering, score, gapanalyse, sitatkontroll, spørsmål, feilkoder, synonymer. Ingen nettverk, database, filer eller klokke. |
| Adaptere | `backend/app/adapters/` | Språkmodell (Anthropic / Demo), PDF-utlesing, lagring (SQLite + kryptering), testsett. |
| Oppsett | `backend/app/config.py`, `backend/app/main.py`, `backend/app/api/avhengigheter.py` | Leser `.env`, bygger adaptere og services én gang ved oppstart, gir dem til rutene. |

```mermaid
flowchart LR
  FE[frontend] -->|HTTP /api via Next.js| API[api]
  API --> SVC[services]
  API --> CORE[core]
  SVC --> CORE
  SVC --> PORT[porter]
  ADP[adapters] -.implementerer.-> PORT
  ADP --> CORE
  MAIN[main / config] --> API
  MAIN --> SVC
  MAIN --> ADP
```

Pilene er den eneste lovlige avhengighetsretningen. `core` avhenger ikke av noe annet lag. `api` bruker fra `core` bare `tekst.kanoniser` og `feilkoder`.

## Invariants & Rules

### AD-1 — Stack og kjøremiljø [ADOPTED]

- **Binds:** all
- **Prevents:** at en story innfører Postgres, Docker, Redis, en proxy eller en ekstern tjeneste sensor må installere eller betale for (SM-3, NFR-9).
- **Rule:** Backend er FastAPI på Python 3.12 med uv; frontend er Next.js (App Router) med React og Tailwind; databasen er SQLite via SQLAlchemy. Appen kjører bare lokalt. Eneste eksterne tjeneste er Anthropic, og bare i normal modus. Nye kjøretidsavhengigheter som krever egen installasjon utenom `uv sync` og `npm install`, er ikke tillatt.

### AD-2 — Én adresse for nettleseren [ADOPTED]

- **Binds:** frontend, api
- **Prevents:** CORS-oppsett, at frontend kaller FastAPI direkte, cookies som ikke følger med, og at proxyen kutter lange kall med en HTML-feil.
- **Rule:** Nettleseren snakker bare med Next.js. `next.config.ts` videresender `/api/*` til FastAPI med `rewrites` og setter `experimental.proxyTimeout: 90_000` (standard er 30 000 ms, som er kortere enn budsjettet i AD-20). Alle API-ruter ligger under `/api/` og står i rutetabellen (Consistency Conventions). API-et kalles bare fra klientkomponenter med relative stier (`/api/...`); serverkomponenter henter aldri data fra API-et.

### AD-3 — Lagdeling og avhengighetsretning [ADOPTED]

- **Binds:** backend
- **Prevents:** logikk i ruter, kjerne som gjør I/O, ulike måter å koble services til ruter, og at CV-en kan sendes ut fra kjernen (NFR-11).
- **Rule:** Avhengigheter følger diagrammet over. `core/` importerer aldri fra `api/`, `services/`, `adapters/`, `anthropic`, `sqlalchemy`, `httpx`, `pypdf` eller filsystemet; unntakene er `lingua` (laster sine innebygde modeller) og `core/synonymer.json`, lest som pakkeressurs med `importlib.resources`. `api/` importerer aldri `adapters/`. `main.py` bygger alle adaptere og services én gang og legger dem på `app.state`; rutene får dem bare via funksjoner i `api/avhengigheter.py` (`Depends`). En pytest leser importene i `core/` med `ast` og feiler ved forbudte moduler.

### AD-4 — All forretningslogikk i backend [ADOPTED]

- **Binds:** frontend, core
- **Prevents:** to implementasjoner av scoringsregelen, klassifiseringen, markeringen eller grensene.
- **Rule:** Språkkontroll, klassifisering, score, gapanalyse, endring i score, sitatkontroll, markering, spørsmål for Ikke funnet og regelen om nøkkelord som er Ikke funnet finnes bare i `backend/app/core/`. Frontend viser verdiene API-et returnerer, søker aldri i tekst for å utheve eller markere, og regner aldri ut eller endrer verdier.

### AD-5 — Deterministisk kjerne uten språkmodell [ADOPTED]

- **Binds:** FR-3, FR-5, FR-6, FR-8, FR-15, FR-21, §7, NFR-1, NFR-11
- **Prevents:** at språk, klassifisering eller score avhenger av språkmodellen, varierer mellom kjøringer eller sammenlignes med ulike regler.
- **Rule:** `core/sprak.py` bygger én `lingua`-detektor med alle språk ved oppstart og avgjør språk med 30-ordsregelen; bokmål og nynorsk gir `nb`, engelsk gir `en`, alt annet gir `SPRAK_IKKE_STOTTET`. `core/klassifisering.py` implementerer Treff-regelen fra PRD §3/FR-5 med egne regler (ingen ekstern NLP) og bruker synonymlisten for Delvis treff. Samme fil har `samme_nokkelord(a, b, sprak, med_synonymer)`: symmetrisk, små bokstaver, bøyningsendelser fjernet, uten sammensetningsregelen. FR-21 bruker den med `med_synonymer=False`, fasitsammenligningen i §7 med `True`. `core/score.py` runder halvveis opp. Samme inndata gir alltid samme utdata.

### AD-6 — Språkmodellporten [ADOPTED]

- **Binds:** FR-4, FR-11–FR-15, NFR-2, NFR-3, NFR-11
- **Prevents:** fri-tekst-parsing med ulike JSON-former, at CV-en sendes ut i trinn 1, og uforutsigbar ventetid.
- **Rule:** Porten har tre operasjoner: `hent_nokkelord(annonse) -> NokkelordSvar {stillingstittel, nokkelord}` som bare får stillingsannonsen; `generer(skrivemodus, cv, annonse, klassifiserte_nokkelord) -> Trinn2Svar` som returnerer alt for skrivemodusen i ett kall; og `har_svar(skrivemodus, annonse, cv) -> bool`. `AnthropicKlient` bruker `claude-haiku-5-5` med `client.messages.parse(output_format=<Pydantic-modell>)` og leser `parsed_output`; `stop_reason` `refusal`, `max_tokens` eller `model_context_window_exceeded` behandles som svar uten forventet form. Klienten opprettes med `timeout=30` og `max_retries=0`. Hver operasjon setter `output_config.effort` og `max_tokens` som konstanter i adapteren (startverdier: `low` og 4 000 for `hent_nokkelord`, `low` og 16 000 for `generer`), siden Haiku 5.5 tenker som standard og tenkningen teller mot `max_tokens`. `har_svar` svarer alltid `True`. Ingen andre deler av koden importerer `anthropic`. Modellnavnet står bare i `config.py` og returneres av `GET /api/status`.

### AD-7 — Demomodus er et adapterbytte [ADOPTED]

- **Binds:** FR-25–FR-27, NFR-4, NFR-12, SM-3
- **Prevents:** `if DEMO_MODE` spredt i koden, og at demomodus og normal modus gir ulik logikk.
- **Rule:** `DEMO_MODE` leses bare i `config.py`. Oppsettet velger `DemoKlient` i stedet for `AnthropicKlient`, `IngenGrenser` i stedet for `MinneGrenser` og `demo.db` i stedet for `app.db`; resten av koden vet ikke hvilken modus den kjører i. `GET /api/status` er eneste sted frontend leser modusen. `DemoKlient` slår opp ferdiginnspilte svar med fingeravtrykkene i AD-18; ukjent fingeravtrykk gir `BARE_TESTPAR`, og `har_svar` sier om trinn 2 finnes for uendret CV. Analysesvaret har `trinn2_tilgjengelig` fra `har_svar`; frontend sammenligner aldri tekster selv.

### AD-8 — Testsett og ferdiginnspilte svar [ADOPTED]

- **Binds:** FR-4, FR-26, FR-27, §7, SM-1, SM-2, SM-3, SM-5
- **Prevents:** to kopier av testsettet, at flere steder tolker Markdown-filene, og ferdiginnspilte svar som ikke stemmer med promptmalen.
- **Rule:** `adapters/testsett.py` er eneste kode som leser `.docs/testdata/`; `DemoKlient`, seeding, innspilling og tester bruker den, og frontend leser aldri filer derfra. Hvert testpar har `testpar.json` med `{id, fagfelt, stillingstittel, sprak}`; fra Markdown leses bare selve teksten, gjennom `kanoniser`. `GET /api/demo/testpar` returnerer `[{id, fagfelt, stillingstittel, sprak, cv, annonse}]`, aldri fasit, og gir `IKKE_FUNNET` utenfor demomodus. Frontend poster testparets tekster til `/api/analyse` som i normal modus; ingen rute tar imot `testpar_id`. Ferdiginnspilte svar ligger i `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json` i formen til portens Pydantic-modeller og lages med `backend/scripts/spill_inn.py`. Promptmalene er Python-moduler i `adapters/sprakmodell/prompter/` med konstanten `PROMPT_VERSJON`; endres en promptmal, økes versjonen og svarene spilles inn på nytt.

### AD-9 — Økten lever bare i nettleserens minne [ADOPTED]

- **Binds:** FR-10, FR-11, FR-26, §6.2, frontend, api
- **Prevents:** CV-er i serverminne eller nettleserlagring, forfalskede nøkkelordlister, og at økten forsvinner ved innlogging.
- **Rule:** API-et er tilstandsløst for trinn 1 og 2. Økten (stillingsannonse, CV, analyseresultat, `nokkelord_token`, trinn 2-svar, om KI-informasjonen i FR-11 er vist, og `analyse_id` etter lagring) holdes i `AnalyseKontekst` i rot-layouten og endres bare gjennom én `useReducer` med navngitte handlinger (`analyse_fullfort`, `cv_endret`, `annonse_endret`, `trinn2_fullfort`, `ki_info_bekreftet`, `lagret`, `nullstill`); `cv_endret` og `annonse_endret` tømmer trinn 2-svar og `analyse_id`, og `annonse_endret` tømmer også tokenet. Ingenting fra økten skrives til `localStorage`, `sessionStorage`, cookies eller IndexedDB; oppdatering av siden avslutter økten. Analysesvaret har `nokkelord_token`: HMAC-SHA256 med `JWT_SECRET` over nøkkelordfingeravtrykket (AD-18) og den eksakte nøkkelordlisten. Serveren tar imot nøkkelord fra klienten bare med gyldig token; ellers hentes nye (ny analyse) eller returneres `NOKKELORD_UGYLDIG` (trinn 2, lagring). Token lages og sjekkes bare i `services/analyse.py`. Innlogging, registrering og utlogging gjøres med `fetch` og klientnavigasjon, aldri med full sideinnlasting.

### AD-10 — Grenser mot misbruk [ADOPTED]

- **Binds:** NFR-12
- **Prevents:** grenser som telles flere steder, på persondata, med kappløp, eller som må vite hvilken modus appen kjører i.
- **Rule:** `services/grenser.py` definerer porten `Grenser` med `reserver_kall(klient_id)` og `reserver_generering(fingeravtrykk)`, som kaster `GRENSE_TIME` eller `GRENSE_TRINN2`. `MinneGrenser` sjekker og øker atomisk under én `threading.Lock`, med glidende vindu på 60 minutter; `IngenGrenser` gjør ingenting og velges i demomodus (AD-7). `klient_id` er `request.client.host`, lest i én avhengighet; videresendingshoder leses aldri, og en felles grense lokalt er godtatt. Hvert kall til språkmodellen, også nye forsøk, reserverer ett av de 20 før kallet. En generering reserverer én av de 3 før første kall, med `fingeravtrykk("grense", annonse, cv)`, og gis ikke tilbake ved feil. Tellerne lagrer aldri tekst og nullstilles ved omstart.

### AD-11 — Ingen dikting håndheves i kjernen [ADOPTED]

- **Binds:** FR-12–FR-15, §6.1, SM-2
- **Prevents:** at tekst fra språkmodellen vises før den er kontrollert, at språkmodellen finner på sitater for spørsmål, og at markeringen gjøres ulikt.
- **Rule:** Alt fra `generer` går gjennom `core/sitatkontroll.py` før det returneres: hvert sitat skal stå ordrett i den kanoniske CV-en (mellomrom og linjeskift normaliseres), forslag og omskrevet tekst som nevner et nøkkelord som er Ikke funnet etter Treff-regelen, forkastes, og hver setning i søknadsbrevutkastet som nevner et slikt nøkkelord får `markert_nokkelord`. Spørsmålene for nøkkelord som er Ikke funnet (FR-12, FR-13) lages deterministisk i `core/sporsmal.py` som `{type: "sporsmal", nokkelord_indeks}` uten sitat; språkmodellen lager dem aldri, og frontend viser teksten fra `meldinger.ts` på CV-ens språk. Pydantic-modellene for trinn 2 krever minst ett sitat per forbedringsforslag, omskrevet tekst, erfaringspunkt og avsnitt, og søknadsbrevutkastet er strukturert som `avsnitt[].setninger[]`. Hvor mange nye forsøk som gjøres, styres av AD-20.

### AD-12 — Lagring eies av lagringsadapteren [ADOPTED]

- **Binds:** FR-19–FR-24, NFR-6, SM-6, SM-7, SM-9
- **Prevents:** to eiere av kontodata, ukryptert lagring og spørringer uten tilgangssjekk.
- **Rule:** Bare `adapters/lagring/` bruker SQLAlchemy. Alle innholdsfelter krypteres med Fernet (`cryptography`) og nøkkelen `ENCRYPTION_KEY` før de skrives: CV-tekst, stillingsannonse, analysenavn, score, analyseresultat og tekst fra trinn 2. Ukryptert lagres bare id-er, `konto_id`, `lagret_cv_id`, tidsstempler, `sprak`, e-post, passordhash og samtykketidspunkt. Hver funksjon i lagringsadapteren tar `konto_id` som påkrevd argument og filtrerer på den; det finnes ingen hent-på-id uten `konto_id`, og andres data gir `IKKE_FUNNET`. Sletting gjøres eksplisitt per tabell i én transaksjon (konto: alle kontoens rader; lagret CV: også analysene som bruker den). Tabellene opprettes med `create_all` ved oppstart; endres modellene i v1, slettes `app.db`.

### AD-13 — Innlogging [ADOPTED]

- **Binds:** FR-17, FR-18, FR-23, FR-24, NFR-5, NFR-6
- **Prevents:** tokenhåndtering i frontend, ulike måter å finne innlogget konto, og gyldige tokener for slettede kontoer.
- **Rule:** Passord hashes med bcrypt og kan være høyst 72 byte. Registrering avvises med `SAMTYKKE_MANGLER` uten `samtykke: true`. Innlogging gir en JWT (PyJWT, HS256, `JWT_SECRET`, utløp etter 7 dager) i en httpOnly-cookie med `SameSite=Strict`; utlogging sletter cookien. Én avhengighet i `api/avhengigheter.py` leser cookien, sjekker at kontoen finnes og gir `konto_id` til rutene, ellers `IKKE_INNLOGGET`; ingen rute leser cookien selv. Frontend ser aldri tokenet og spør `GET /api/konto/meg` om hvem som er innlogget.

### AD-14 — Nøkler, moduser og demokonto ved oppstart [ADOPTED]

- **Binds:** FR-25, FR-27, FR-28, NFR-5, SM-3
- **Prevents:** at appen starter i normal modus med manglende eller ugyldige nøkler, at sensor trenger nøkler i demomodus, og at databasefiler havner i Git.
- **Rule:** `.env.example` har `DEMO_MODE=true` og tomme verdier for alle hemmeligheter; `config.py` behandler en tom verdi som manglende. I normal modus nekter appen å starte uten `ANTHROPIC_API_KEY`, en gyldig Fernet-nøkkel i `ENCRYPTION_KEY` og en `JWT_SECRET` på minst 32 tegn. I demomodus lages midlertidige nøkler når de mangler, `demo.db` slettes og lages på nytt ved hver oppstart, og `services/historikk.seed_demokonto()` lager demokontoen `demo@seksti-sju.local` / `demo1234` (konstanter i `config.py`, gjentatt i README) med én lagret analyse per testpar gjennom samme vei som `POST /api/analyser`, slik at minst ett gap går igjen. Registrering er tillatt i demomodus; kontoene forsvinner ved omstart. `.env` og `*.db` står i `.gitignore`.

### AD-15 — Feilkontrakt [ADOPTED]

- **Binds:** api, frontend, alle feilmeldinger i EXPERIENCE (Voice and Tone)
- **Prevents:** at samme feil får ulik kode, tekst eller form, at FastAPIs standardsvar (med innsendt tekst) når klienten, og at backend og frontend skriver hver sin melding.
- **Rule:** Alle feil har formen `{"feil": [{"kode", "felt", "detaljer"}]}`, der `felt` er `annonse`, `cv`, `pdf`, `epost`, `passord` eller `null`. Kodene og HTTP-statusen deres står bare i `core/feilkoder.py` (`StrEnum`): `TOM_TEKST` 400, `ANNONSE_FOR_LANG` 400, `PDF_UGYLDIG` 400, `PDF_UTEN_TEKST` 422, `SPRAK_ULIKT` 422 (`detaljer: {cv, annonse}`), `SPRAK_IKKE_STOTTET` 422, `SPRAK_FOR_KORT` 422, `INGEN_NOKKELORD` 422, `BARE_TESTPAR` 422, `NOKKELORD_UGYLDIG` 400, `GRENSE_TIME` 429, `GRENSE_TRINN2` 429, `TIDSAVBRUDD` 504, `UGYLDIG_SVAR` 502, `SITATKONTROLL_FEILET` 502, `IKKE_INNLOGGET` 401, `FEIL_INNLOGGING` 401, `EPOST_I_BRUK` 409, `SAMTYKKE_MANGLER` 400, `IKKE_FUNNET` 404, `UGYLDIG_FORESPORSEL` 400, `INTERN_FEIL` 500. Innholdsgrenser (tom tekst, 15 000 tegn, 5 MB) sjekkes i services og `core`, ikke med Pydantic-lengder. `main.py` registrerer handlere for `RequestValidationError`, `HTTPException` og ukjente unntak, uten innsendte verdier. Backend sender aldri meldingstekst; frontend eier alle norske tekster i `frontend/lib/meldinger.ts`, slått opp på kode, og gjør ethvert svar utenfor kontrakten til `INTERN_FEIL`. Nye koder legges i enumen og `meldinger.ts` i samme commit; en test sjekker at alle koder har en tekst.

### AD-16 — API-typer genereres [ADOPTED]

- **Binds:** api, frontend
- **Prevents:** at TypeScript-typer og Pydantic-modeller glir fra hverandre.
- **Rule:** Pydantic-modellene i `backend/app/api/skjema.py` er fasit. `frontend/lib/api-typer.ts` genereres fra FastAPIs OpenAPI med `openapi-typescript` (`npm run typer`) og redigeres aldri for hånd.

### AD-17 — Ingen persondata i logger [ADOPTED]

- **Binds:** NFR-7, SM-9
- **Prevents:** at CV-er eller stillingsannonser havner i loggutskrift, også ved feil.
- **Rule:** Loggen skriver bare rute, metode, status, varighet og feilkode. Forespørsels- og svarinnhold, CV-er, stillingsannonser, nøkkelord, PDF-filer og tekst fra trinn 2 logges aldri, heller ikke ved unntak; `str(exc)` for valideringsfeil skrives aldri. En test analyserer en kjent CV, sender en for lang stillingsannonse og fremprovoserer et ugyldig svar fra språkmodellen, og søker deretter i loggutskriften etter setninger fra tekstene.

### AD-18 — Kanonisk tekst og fingeravtrykk

- **Binds:** FR-1, FR-2, FR-10, FR-15, FR-26, NFR-12, AD-7, AD-9, AD-10, AD-11
- **Prevents:** at demomodus feiler på Windows (CRLF fra Git mot LF fra nettleseren) eller med ulik Unicode-form, og at fingeravtrykk lages ulikt flere steder.
- **Rule:** `core/tekst.py` har `kanoniser(tekst)`: Unicode NFC, `\r\n` og `\r` til `\n`, BOM og nulltegn fjernet, mellomrom på slutten av hver linje fjernet, tomme linjer først og sist fjernet. API-laget kanoniserer alle innkommende tekstfelter før validering, all videre bruk bruker den kanoniske teksten, og svarene gir den tilbake (`cv`, `annonse`) slik at frontend viser den. `core/fingeravtrykk.py` har én funksjon `fingeravtrykk(*deler)`: SHA-256 av `json.dumps(list(deler), ensure_ascii=False, separators=(",", ":"))` i UTF-8. Ingen annen kode kaller `hashlib`. Nøklene er `fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse)`, `fingeravtrykk("generer", PROMPT_VERSJON, skrivemodus, annonse, cv)` og `fingeravtrykk("grense", annonse, cv)`. `.gitattributes` setter `.docs/testdata/** text eol=lf`, og en test fingeravtrykker testparene lest fra disk og sjekker at svarfilene finnes.

### AD-19 — Lagringsflyt

- **Binds:** FR-19–FR-23, FR-27, AD-4, AD-12
- **Prevents:** at klienten lagrer en forfalsket score, at trinn 2-tekst forsvinner ved lagring, duplikater og ulik behandling av lagrede CV-er.
- **Rule:** `POST /api/analyser` tar imot `{navn, cv, annonse, nokkelord, nokkelord_token, lagret_cv_id?, trinn2?}`. Serveren sjekker tokenet (AD-9), regner analysen på nytt med `core` og lagrer **sitt eget** `AnalyseResultat` som øyeblikksbilde; score eller klassifisering fra klienten tas aldri imot. Trinn 2-tekst kontrolleres på nytt med `core/sitatkontroll.py` og avvises med `SITATKONTROLL_FEILET` hvis den ikke består. Ny lagring i samme økt gjøres med `PUT /api/analyser/{id}` når `AnalyseKontekst` har `analyse_id`; ellers lages en ny rad. Hver `ANALYSE` peker på nøyaktig én `LAGRET_CV`: `lagret_cv_id` gjenbrukes bare når den tilhører kontoen og den dekrypterte teksten er lik `cv`; ellers lages en ny. Trinn 1 og 2 tar aldri imot `lagret_cv_id`; klienten henter teksten med `GET /api/cver/{id}` og poster den som vanlig tekst. «Åpne» viser øyeblikksbildet uendret, og tilbakevendende gap (FR-21) leses fra øyeblikksbildene.

### AD-20 — Trinn 2-kontrakt og budsjett for nye forsøk

- **Binds:** FR-11–FR-16, FR-26, NFR-2, NFR-3, AD-6, AD-10, AD-11
- **Prevents:** at klienten sender klassifisering eller sitater, at én generering blir flere kall, og at nye forsøk hoper seg opp forbi proxyens tidsgrense.
- **Rule:** `POST /api/forbedre` tar imot `{cv, annonse, nokkelord, nokkelord_token, skrivemodus}` og aldri klassifisering, score eller sitater fra klienten. Servicen kjører samme løp som analysen (AD-21) og kaller deretter `generer` én gang per generering. Hver analyse og hver generering har et budsjett på høyst 2 kall til porten, felles for svar uten forventet form (NFR-2) og feilet sitatkontroll (AD-11); løkken ligger i én hjelpefunksjon i `services/` som både analyse og forbedre bruker. `TIDSAVBRUDD` prøves ikke på nytt. Er budsjettet brukt opp, returneres koden for siste feil.

### AD-21 — Analysekontrakten

- **Binds:** FR-4–FR-10, FR-19, FR-21, FR-26, AD-4, AD-16
- **Prevents:** ulike former på analyseresultatet mellom Resultat, Forbedre, lagring, historikk og seeding, og at frontend må regne for å utheve eller vise endring.
- **Rule:** `POST /api/analyse` tar imot `{cv, annonse, nokkelord?, nokkelord_token?, forrige_cv?}`. Analysen går alltid i rekkefølgen `kanoniser` → innholdsgrenser → språk for begge tekster → gjenbruk av nøkkelord (gyldig token) eller `reserver_kall` + `hent_nokkelord` → klassifisering → score → endring, likt i begge moduser og før `reserver_generering` i trinn 2. `api/skjema.py` definerer `AnalyseResultat {cv, annonse, sprak, stillingstittel, nokkelord: [NokkelordResultat], score, fordeling {treff, delvis_treff, ikke_funnet}, gap: [indeks], merknader: [kode], nokkelord_token, nokkelord_gjenbrukt, trinn2_tilgjengelig, endring}`. `NokkelordResultat` er `{indeks, tekst, klassifisering, sitat, synonym, annonse_sitat}`, og `Sitat` er `{deler: [{tekst, uthevet}]}`: segmenter, aldri tegnposisjoner. Nøkkelordidentitet innenfor en analyse er `indeks` i rekkefølgen fra porten, etter at duplikater er fjernet med Treff-regelen; trinn 2, gap og endring viser bare til `indeks`. 1–9 nøkkelord gir svar med `merknader: ["FA_NOKKELORD"]`; 0 gir `INGEN_NOKKELORD`. Med `forrige_cv` klassifiserer kjernen begge CV-ene mot samme liste og fyller `endring {forrige_score, ny_score, endrede: [{indeks, fra, til}]}`.

### AD-22 — PDF-utlesing

- **Binds:** FR-2, NFR-7, NFR-11
- **Prevents:** at PDF-er tas imot flere steder, at teksten ikke kan vises før analysen, og ulike regler for «ingen lesbar tekst».
- **Rule:** `POST /api/cv/pdf` (multipart, feltet `fil`) er eneste sted en PDF tas imot. `services/pdf.py` leser filen i biter og avbryter over 5 MB, krever at den starter med `%PDF-`, og kaller `adapters/pdf.py` (pypdf). Svaret er `{"cv": <kanonisk tekst>}`; færre enn 20 ikke-blanke tegn gir `PDF_UTEN_TEKST`. Filen lagres aldri på disk og logges aldri. `/api/analyse` tar bare imot tekst.

### AD-23 — Synonymlisten

- **Binds:** FR-5, §7, AD-5, AD-8
- **Prevents:** to kopier av synonymparene og at klassifiseringen og testene bruker ulike lister.
- **Rule:** Synonymlisten er produktdata i `backend/app/core/synonymer.json` (`{"nb": [[a, b], …], "en": [[a, b], …]}`), lastet som pakkeressurs. `.docs/testdata/synonymliste.md` er dokumentasjonen og begrunnelsen; en test sjekker at parene i de to filene er like. Ingen annen kode har synonympar.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Ruter | `GET /api/status` · `GET /api/demo/testpar` · `POST /api/cv/pdf` · `POST /api/analyse` · `POST /api/forbedre` · `POST /api/konto` (registrer) · `POST /api/konto/logg-inn` · `POST /api/konto/logg-ut` · `GET /api/konto/meg` · `DELETE /api/konto` · `GET`/`POST /api/analyser` · `GET`/`PUT`/`DELETE /api/analyser/{id}` · `GET /api/cver` · `GET`/`DELETE /api/cver/{id}` · `GET /api/gap` · `GET /api/mine-data`. Nye ruter legges inn her. |
| Navn i kode | Domenebegrepene fra PRD §3 på norsk uten æøå (æ→ae, ø→o, å→a): `nokkelord`, `klassifisering`, `sitat`, `gapanalyse`, `skrivemodus`. Python-moduler og -funksjoner i `snake_case`, React-komponenter i `PascalCase`, flertall for samlinger i ruter. |
| Klassifisering og skrivemodus | Verdier i API og kode: `treff`, `delvis_treff`, `ikke_funnet`; `foresla`, `skriv_om`. |
| JSON | Nøkler i `snake_case` (Pydantic-standard) i begge retninger. |
| Id-er og tid | Id-er er UUID4 som streng. Tidspunkter er ISO 8601 i UTC; frontend viser lokal dato. |
| Språkfelt | `sprak` er `"nb"` eller `"en"` i alle svar med innhold, også i historikken; frontend setter `lang="en"` på engelsk innhold (EXPERIENCE). |
| Feil | Alltid feilkontrakten i AD-15; aldri tekstmelding fra backend. |
| Konfigurasjon | Bare `config.py` leser miljøvariabler: `DEMO_MODE`, `ANTHROPIC_API_KEY`, `ENCRYPTION_KEY`, `JWT_SECRET`. Databasefila velges av modusen (`app.db` eller `demo.db` i `backend/`). |
| Frontend-tilstand | Økten bare i `AnalyseKontekst` (AD-9); temavalget bare i `localStorage` (EXPERIENCE). Ingen annen nettleserlagring. |
| Fremdrift | Trinnene i fremdriftskortet (EXPERIENCE) tidsstyres i frontend; det finnes ingen statusrute. |
| Stil | Farger, mål og typografi fra DESIGN.md som CSS-variabler i Tailwind 4; komponenter lages fra mockupene, uten komponentbibliotek. |
| Tester | pytest i `backend/tests/`, uten nett og nøkkel, mot `.docs/testdata/` via `adapters/testsett.py`. Arkitekturtester for AD-3, AD-6 (`anthropic` bare i språkmodelladapteren) og AD-12 (`sqlalchemy` bare i lagringsadapteren). NFR-11 testes med en spion-port som bekrefter at CV-teksten aldri gis til `hent_nokkelord`. Én Playwright-test av demoflyten hvis tiden tillater. |

## Stack

| Name | Version |
| --- | --- |
| Python (via uv) | 3.12 |
| uv | 0.12 eller nyere |
| FastAPI | 0.165.0 |
| Uvicorn | 0.55.0 |
| Pydantic | 2.14.4 |
| python-multipart | 0.0.34 |
| SQLAlchemy | 2.1.9 |
| SQLite | følger Python |
| anthropic (Python SDK) | 2.14.0 |
| Modell | `claude-haiku-5-5` |
| pypdf | 7.2.0 |
| lingua-language-detector | 2.2.0 |
| cryptography (Fernet) | 50.0.2 |
| bcrypt | 5.0.0 |
| PyJWT | 2.15.1 |
| pytest | 9.2.0 |
| httpx (for FastAPIs `TestClient`) | 0.29.0 |
| Node.js | 20.9 eller nyere (testet på 26) |
| Next.js | 16.4.6 |
| React | 19.3.1 |
| TypeScript | 5.9.3 |
| Tailwind CSS | 4.3.5 |
| openapi-typescript | 7.13.0 |
| concurrently | 10.0.7 |
| @playwright/test | 1.65.1 |

## Structural Seed

### Kjøremiljø

```mermaid
flowchart LR
  B[Nettleser] -->|localhost:3000| N[Next.js dev-server]
  N -->|/api/* videresendes| F[FastAPI localhost:8000]
  F --> DB[(SQLite: app.db eller demo.db)]
  F --> T[.docs/testdata]
  F -->|bare normal modus| A[Anthropic API: claude-haiku-5-5]
```

| Miljø | Hvordan | Språkmodell | Grenser | Database | Nøkler |
| --- | --- | --- | --- | --- | --- |
| Demomodus | `DEMO_MODE=true`, `npm run dev` | `DemoKlient` | `IngenGrenser` | `demo.db`, ny ved hver oppstart | Ingen nødvendig |
| Normal modus | `DEMO_MODE=false`, `npm run dev` | `AnthropicKlient` | `MinneGrenser` | `app.db` | `ANTHROPIC_API_KEY`, `ENCRYPTION_KEY`, `JWT_SECRET` |
| Test | `uv run pytest` | `DemoKlient` eller testdobbel | `MinneGrenser` | SQLite i minnet | Ingen |

Appen publiseres ikke (NFR-9). Oppstart etter README: installer uv og Node, `uv sync` i `backend/`, `npm install` i rot og `frontend/`, kopier `.env.example` til `.env`, `npm run dev`. README har også demokontoens innlogging.

Frontend lages med `npx create-next-app@16.4.6 frontend --yes` (App Router, TypeScript, Tailwind) og beholder malens oppsett, med to endringer: `cacheComponents: false` i `next.config.ts` og `typescript` låst til 5.9.3. `frontend/AGENTS.md` fra malen beholdes.

### Datamodell (trinn 3)

```mermaid
erDiagram
  KONTO ||--o{ LAGRET_CV : eier
  KONTO ||--o{ ANALYSE : eier
  LAGRET_CV ||--o{ ANALYSE : "brukt i"
```

Innholdsfeltene i `LAGRET_CV` og `ANALYSE` er kryptert etter AD-12. Hver `ANALYSE` peker på én `LAGRET_CV` (AD-19). Tilbakevendende gap (FR-21) beregnes ved lesing, ikke lagret.

### Kildetre

```text
/
  package.json            # npm run dev (concurrently), npm run typer; engines: node >= 20.9
  .env.example            # DEMO_MODE=true, tomme hemmeligheter
  .gitattributes          # .docs/testdata/** text eol=lf
  backend/
    pyproject.toml
    app/
      main.py             # bygger adaptere og services, feilhandlere
      config.py           # eneste sted miljøvariabler leses
      api/                # ruter, skjema.py (Pydantic), avhengigheter.py
      services/           # analyse, forbedre, pdf, konto, historikk, grenser
      core/               # tekst, fingeravtrykk, sprak, klassifisering, score, gapanalyse,
                          # sitatkontroll, sporsmal, feilkoder, synonymer.json
      adapters/
        sprakmodell/      # port, anthropic_klient, demo_klient, prompter/
        pdf.py
        testsett.py       # eneste leser av .docs/testdata
        lagring/          # modeller, kryptering, repo
    scripts/
      spill_inn.py        # spiller inn ferdiginnspilte svar med AnthropicKlient
    tests/
  frontend/
    next.config.ts        # videresending av /api/*, proxy-tidsgrense
    app/                  # sider: analyse, resultat, slik-regnes-scoren, forbedre, logg-inn, historikk, mine-data
    components/
    lib/                  # api.ts, api-typer.ts (generert), meldinger.ts, AnalyseKontekst
  .docs/testdata/
    <testpar>/testpar.json
    ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
| --- | --- | --- |
| FR-1 Stillingsannonse | `frontend` skjema, `api`, `services/analyse` | AD-15, AD-18, AD-21 |
| FR-2 CV og PDF | `services/pdf`, `adapters/pdf.py` | AD-22 |
| FR-3 Språkkontroll | `core/sprak.py` | AD-5, AD-21 |
| FR-4 Nøkkelordutvinning | `adapters/sprakmodell` via `services/analyse` | AD-6, AD-7, AD-8, AD-21 |
| FR-5–FR-8 Klassifisering, score, forklaring, gapanalyse | `core/` | AD-4, AD-5, AD-21, AD-23 |
| FR-9 Slik regnes scoren | `frontend` (statisk side) | AD-4 |
| FR-10 Analysere på nytt | `AnalyseKontekst`, `services/analyse` | AD-9, AD-21 |
| FR-11–FR-16 Trinn 2 | `services/forbedre`, `adapters/sprakmodell`, `core/sitatkontroll.py`, `core/sporsmal.py`, `frontend` | AD-6, AD-9, AD-10, AD-11, AD-20 |
| FR-17, FR-18 Konto og innlogging | `services/konto`, `api/avhengigheter.py` | AD-13 |
| FR-19–FR-23 Lagring, historikk, gap, sletting | `services/historikk`, `adapters/lagring` | AD-5, AD-12, AD-19 |
| FR-24 Tilgangskontroll | `adapters/lagring`, `api/avhengigheter.py` | AD-12, AD-13 |
| FR-25–FR-27 Demomodus | `config.py`, `adapters/sprakmodell/demo_klient.py`, `adapters/testsett.py`, seeding | AD-7, AD-8, AD-14, AD-18 |
| FR-28 Oppsett etter README | rot-`package.json`, `.env.example`, README | AD-1, AD-14 |
| NFR-2, NFR-3 Usikre svar og tidsavbrudd | `adapters/sprakmodell`, `services/` | AD-6, AD-20 |
| NFR-6, NFR-7 Sikkerhet og logger | `adapters/lagring`, logging-oppsett | AD-12, AD-13, AD-17 |
| NFR-8–NFR-10 Språk, plattform, UU | `frontend` | AD-15, Consistency Conventions, DESIGN/EXPERIENCE |
| NFR-11 CV-en ut i trinn 1 | `adapters/sprakmodell/port` | AD-3, AD-6 |
| NFR-12 Grenser | `services/grenser.py` | AD-10 |

## Deferred

| Utsatt | Hvorfor det kan vente |
| --- | --- |
| Postgres, Docker, proxy og hosting | NFR-9: lokal app. SQLAlchemy gjør byttet lite hvis appen publiseres senere. |
| Migreringsverktøy (Alembic) | Ingen produksjonsdata å migrere i v1; `create_all` og sletting av `app.db` holder. |
| Backup, overvåking, e-post, betaling | Ikke i PRD-ens omfang. |
| Grense på innloggingsruter | Lokal app uten offentlig tilgang; technology.md har det, men det er bevisst utelatt i v1. |
| Nøkkelrotasjon for `ENCRYPTION_KEY` | Kursapp uten langvarig drift; vurderes før eventuell bruk utenfor kurset (PRD §6.2). |
| CI (for eksempel GitHub Actions) | Testene kjøres lokalt med `uv run pytest`; kan legges til uten å endre arkitekturen. |
| Strømming av svar fra språkmodellen | NFR-4 krever bare fremdrift; fremdriftskortet tidsstyres i frontend. |
| Prompt-caching og innsatsnivå | Kostnaden er lav (Haiku 5.5, forbrukstak ca. 100 kr). `effort=low` for nøkkelordutvinning er en antakelse som justeres ved manuell kontroll (§7). |
| Komponentbibliotek (shadcn/ui) | Mockupene dekker komponentene; kan innføres senere uten å bryte AD-ene. |
| Flere Playwright-tester | Én test av demoflyten først; utvides hvis tiden tillater. |

## Åpne spørsmål

Ingen. Begge spørsmålene ble avgjort 2026-12-01:

| Spørsmål | Avgjørelse |
| --- | --- |
| Skal PRD-ens FR-14, FR-15 og SM-2 skjerpes slik at hver setning om erfaring må ha et sitat? | Nei. Sitat kreves per forbedringsforslag, omskrevet tekst, erfaringspunkt og avsnitt, som i AD-11; briefen er justert til PRD-en. |
| UX-teksten for grensen på 3 genereringer stemte ikke med grensen per stillingsannonse og CV (AD-10, NFR-12). | EXPERIENCE.md sier nå «Endre CV-en eller annonsen for å lage flere.» |
