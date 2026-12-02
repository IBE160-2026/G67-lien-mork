---
stepsCompleted: ["step-01-validate-prerequisites", "step-02-design-epics", "step-03-create-stories", "step-04-final-validation"]
inputDocuments:
  - .docs/planning-artifacts/prds/prd-Seksti-sju-2026-11-02/prd.md
  - .docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md
  - .docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md
  - .docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md
  - .docs/testdata/
---

# Seksti-sju - Epic Breakdown

## Overview

Dette dokumentet deler kravene fra PRD-en, UX-dokumentene (DESIGN.md og EXPERIENCE.md) og arkitektur-spinen opp i epics og stories som kan bygges. Begrepene følger PRD §3. Stories viser til FR-, NFR-, AD- og UX-DR-numre.

## Requirements Inventory

### Functional Requirements

**Trinn 1 — Analyse**
- FR-1: Studenten kan lime inn en stillingsannonse. Tomt felt eller bare blanktegn stopper analysen med beskjed; over 15 000 tegn avvises med beskjed om å korte ned.
- FR-2: Studenten kan lime inn CV-en som tekst eller laste opp PDF. Utlest tekst vises før analysen og kan rettes; PDF uten lesbar tekst gir beskjed om å lime inn; bare PDF, høyst 5 MB.
- FR-3: Språket (norsk eller engelsk) avgjøres i kode uten språkmodell. Ulike språk, et tredje språk eller under 30 ord stopper analysen med egen beskjed; engelske fagord i norsk CV gjør den ikke engelsk.
- FR-4: 10–15 nøkkelord hentes fra stillingsannonsen med ett kall og promptmalen: samme språk som annonsen, 1–3 ord i grunnform, myke ferdigheter bare som korte ord. Færre enn 10 vises med beskjed. Bare annonsen sendes. Ferdiginnspilte svar knyttes til promptmalens versjon.
- FR-5: Hvert nøkkelord klassifiseres som Treff, Delvis treff eller Ikke funnet i kode, etter definisjonene i §3 og tabellen i FR-5. Samme input gir samme klassifisering; synonymlisten gjelder innenfor ett språk.
- FR-6: Score etter formelen i §3 med fordeling; halvveis rundes opp (12 nøkkelord, 7 Treff, 1 Delvis treff gir 63). Uten nøkkelord vises feil, ikke score. Scoren regnes aldri av språkmodellen.
- FR-7: Forklaring per nøkkelord: sitat (hele setningen eller linjen der ordet står første gang, med treffordet uthevet) ved Treff og Delvis treff, synonymet ved Delvis treff, tekst ved Ikke funnet; klassifisering med tekst eller ikon i tillegg til farge.
- FR-8: Gapanalysen vises samlet under nøkkelordene i nøkkelordlistens rekkefølge; uten gap sier appen at alt er funnet.
- FR-9: «Slik regnes scoren» viser klassifiseringene, formelen og et regneeksempel, og sier at scoren er verktøyets egen regel og at ekte ATS-er er ulike og ikke offentlige.
- FR-10: Studenten kan endre CV-en og analysere på nytt mot samme stillingsannonse; nøkkelordene gjenbrukes så lenge annonsen er uendret i økten. Når økten er over, er alt borte; ingenting lagres på serveren.

**Trinn 2 — Forbedringsforslag og søknadsbrev**
- FR-11: Studenten velger skrivemodus (Foreslå forhåndsvalgt, eller Skriv om) før hver generering. Før første generering i en økt får studenten vite at CV og annonse sendes til språkmodellen, og hvilken leverandør.
- FR-12: Foreslå gir høyst 8 forbedringsforslag, hvert knyttet til minst ett nøkkelord og med sitat. For Ikke funnet er forslaget et spørsmål («Har du erfaring med …? Legg det i så fall til selv») uten ferdig tekst.
- FR-13: Skriv om gir omskrevet tekst ved siden av sitatet den erstatter. Kan inneholde Treff og Delvis treff, aldri Ikke funnet (kontrolleres i kode, brudd forkastes). Delvis treff kan skrives om til eksakt form. Ikke funnet gir spørsmål som i FR-12.
- FR-14: Foreslå gir brevdisposisjon (innledning, motivasjon, relevant erfaring, avslutning; erfaringspunkter med sitater). Skriv om gir søknadsbrevutkast der hvert avsnitt viser sitatene det bygger på, og setninger som nevner et nøkkelord som er Ikke funnet, markeres. Nøytral tone, ingen tonevalg.
- FR-15: Før noe vises, kontrolleres det i kode at hvert sitat står ordrett i CV-en (mellomrom og linjeskift regnes ikke som avvik). Brudd forkastes med ett nytt forsøk; feiler det igjen, får studenten beskjed.
- FR-16: Gapanalysen, hvert forbedringsforslag, hver omskrevet tekst, brevdisposisjonen og søknadsbrevutkastet kan kopieres med én knapp, uten sitathenvisninger og markeringer. Ingenting lastes ned som fil.

**Trinn 3 — Konto og historikk**
- FR-17: Konto med e-post og passord opprettes bare etter samtykke til hva som lagres, at det lagres til studenten sletter det, og at tekst sendes til språkmodellen i trinn 2. Ingen Feide/Google, e-postbekreftelse eller tilbakestilling.
- FR-18: Logge inn og ut. Feil e-post eller passord gir samme feilmelding.
- FR-19: En innlogget student kan lagre en analyse med tilhørende tekst fra trinn 2 ved å trykke «Lagre»; CV-er, stillingsannonser og resultater lagres kryptert.
- FR-20: Historikken viser dato, score og navnet studenten ga analysen; en lagret CV kan velges i stedet for å legge inn CV-en på nytt.
- FR-21: Tilbakevendende gap: et nøkkelord som er Ikke funnet i minst to lagrede analyser vises med antall («Ikke funnet i 3 av 5 analyser»); «SQL» og «sql» er samme gap.
- FR-22: Studenten ser alt som er lagret (hver lagret CV og analyse); antall rader vist er lik antall rader i databasen.
- FR-23: Studenten kan slette en analyse, en lagret CV eller hele kontoen; må bekreftes og kan ikke angres; etter kontosletting finnes ingen rader knyttet til kontoen.
- FR-24: En student får bare tilgang til egen konto og historikk; forespørsel etter andres data avvises også når id-en er kjent.

**Demomodus og kjørbarhet**
- FR-25: Appen kan startes i demomodus med én miljøvariabel uten API-nøkkel; ingen kall til språkmodellen; synlig banner.
- FR-26: I demomodus kan et av fem testpar velges og brukes i trinn 1 og trinn 2 med begge skrivemodusene; samme resultat hver gang; CV-en kan endres og analyseres på nytt, men trinn 2 bare for uendret CV; egne tekster kan ikke analyseres.
- FR-27: I demomodus finnes en demokonto med historikk fra testsettet; innloggingen står i README; finnes ikke i normal modus.
- FR-28: `.env.example` med alle miljøvariabler og plassholdere; README beskriver demomodus uten nøkler og normal modus med egen nøkkel; en person utenfor gruppen kan starte i demomodus uten hjelp; `.env` i `.gitignore`, ingen nøkler i repoet.

### NonFunctional Requirements

- NFR-1 Forutsigbarhet: klassifisering og score er ren kode med samme resultat for samme nøkkelordliste og CV; automatiske tester bruker ferdiginnspilte svar; språkmodellens svar kontrolleres manuelt.
- NFR-2 Usikre svar: svar uten forventet form prøves én gang til, deretter feilmelding; aldri halvferdig score.
- NFR-3 Tidsavbrudd: svarer ikke språkmodellen innen 30 sekunder, får studenten feilmelding og kan prøve igjen.
- NFR-4 Responstid: trinn 1 innen 15 sekunder i normal modus og 2 sekunder i demomodus; trinn 2 viser fremdrift.
- NFR-5 Hemmeligheter: API-nøkkel og krypteringsnøkkel bare i `.env`, utenfor Git.
- NFR-6 Sikkerhet i trinn 3: passord som sikre hasher; CV-er, stillingsannonser og resultater kryptert i databasen; testes ved å lese feltene direkte.
- NFR-7 Ingen persondata i logger, i noe trinn; testes ved å søke etter en CV-setning i loggutskriften.
- NFR-8 Språk: grensesnittet på norsk bokmål; nøkkelord, forklaringer og tekst fra trinn 2 på CV-ens og annonsens språk.
- NFR-9 Plattform: lokal webapp; oppdaterte Chrome, Firefox og Edge på PC; ingen horisontal rulling ved 375 px.
- NFR-10 Universell utforming: alt med tastatur, brødtekst minst 4,5:1, status aldri bare farge; ingen full WCAG-revisjon.
- NFR-11 CV-en forlater ikke appen i trinn 1: språk, nøkkelordutvinning, klassifisering og score uten at CV-en sendes ut; testes med blokkert nettverk og i demomodus.
- NFR-12 Misbruk: høyst 20 kall til språkmodellen per time per bruker og høyst 3 genereringer i trinn 2 per analyse i normal modus; ikke i demomodus; testes automatisk (kall nr. 21 avvises).

### Additional Requirements

Fra arkitektur-spinen (AD-1–AD-23). Ingen egen starter for backend; frontend lages med en navngitt mal (første story).

- **Startmal (epic 1, story 1):** frontend lages med `npx create-next-app@16.4.6 frontend --yes` (App Router, TypeScript, Tailwind), med `cacheComponents: false` og `typescript` låst til 5.9.3; backend er et uv-prosjekt (Python 3.12) med FastAPI, og rot-`package.json` starter begge med `npm run dev` (concurrently) og har `engines: node >= 20.9`. (AD-1, Structural Seed)
- Én adresse: Next.js videresender `/api/*` til FastAPI med `rewrites` og `experimental.proxyTimeout: 90_000`; API-et kalles bare fra klientkomponenter. (AD-2)
- Lagdeling med porter og adaptere: `api/` → `services/` → `core/`, adaptere implementerer porter; `main.py` bygger alt én gang på `app.state`, rutene får det via `api/avhengigheter.py`; arkitekturtester sjekker importene. (AD-3, AD-6, AD-12)
- All forretningslogikk i `core/`; frontend regner, uthever og markerer aldri selv. (AD-4)
- Deterministisk kjerne: `lingua` med alle språk bygget ved oppstart (bokmål og nynorsk gir `nb`), egne Treff-regler, `samme_nokkelord` for FR-21 og fasit. (AD-5)
- Språkmodellporten med `hent_nokkelord`, `generer`, `har_svar`; `AnthropicKlient` med `claude-haiku-5-5`, `messages.parse`, `timeout=30`, `max_retries=0`, `effort`/`max_tokens` per operasjon. (AD-6)
- Demomodus som adapterbytte (`DemoKlient`, `IngenGrenser`, `demo.db`), `GET /api/status`, `trinn2_tilgjengelig`. (AD-7)
- Testsett-adapter som eneste leser av `.docs/testdata/`, `testpar.json` per testpar, `GET /api/demo/testpar`, ferdiginnspilte svar i `ferdiginnspilt/<PROMPT_VERSJON>/`, innspillingsskript `backend/scripts/spill_inn.py`. (AD-8)
- Økten i `AnalyseKontekst` (`useReducer`, navngitte handlinger), ingen nettleserlagring for økten, HMAC-signert `nokkelord_token`, innlogging uten full sideinnlasting. (AD-9)
- Grenser som port (`MinneGrenser`/`IngenGrenser`), atomisk, per `request.client.host`, reservasjon før hvert kall. (AD-10)
- Sitatkontroll, markering og spørsmål for Ikke funnet i kjernen; strukturerte Pydantic-modeller for trinn 2. (AD-11)
- Lagringsadapter som eneste SQLAlchemy-bruker; Fernet-kryptering av alt innhold; `konto_id` påkrevd i alle funksjoner; eksplisitt sletting i én transaksjon; `create_all`. (AD-12)
- Innlogging: bcrypt (høyst 72 byte), JWT HS256 i httpOnly-cookie `SameSite=Strict`, 7 dagers utløp, avhengighet som sjekker at kontoen finnes, samtykke håndheves på serveren. (AD-13)
- Oppstart: `.env.example` med `DEMO_MODE=true` og tomme hemmeligheter; nøkkelsjekk i normal modus; midlertidige nøkler og ny `demo.db` i demomodus; seeding av `demo@seksti-sju.local` / `demo1234`; `.env` og `*.db` i `.gitignore`. (AD-14)
- Feilkontrakt `{"feil": [{kode, felt, detaljer}]}` med fast katalog i `core/feilkoder.py`, handlere for valideringsfeil og ukjente unntak, `meldinger.ts` i frontend og test for at alle koder har tekst. (AD-15)
- Genererte TypeScript-typer fra OpenAPI med `openapi-typescript` (`npm run typer`). (AD-16)
- Logging uten persondata og test for det. (AD-17)
- Kanonisk tekst (`kanoniser`) og én `fingeravtrykk`-funksjon; `.gitattributes` med `eol=lf` for testdata. (AD-18)
- Lagringsflyt: serveren regner analysen på nytt ved «Lagre», sitatkontrollerer trinn 2-tekst, `PUT` med `analyse_id`, hver analyse peker på én lagret CV. (AD-19)
- Trinn 2-kontrakt: `POST /api/forbedre` uten klassifisering fra klienten, ett `generer`-kall per generering, budsjett på 2 kall, tidsavbrudd prøves ikke på nytt. (AD-20)
- Analysekontrakten `AnalyseResultat` med fast rekkefølge i analysen, indeks som nøkkelordidentitet, sitat som segmenter, `endring` via `forrige_cv`. (AD-21)
- PDF-rute `POST /api/cv/pdf`, høyst 5 MB, `%PDF-`, færre enn 20 tegn gir `PDF_UTEN_TEKST`; ingen lagring eller logging av filen. (AD-22)
- Synonymlisten som pakkeressurs `core/synonymer.json`, med test mot `.docs/testdata/synonymliste.md`. (AD-23)
- Rutetabellen i Consistency Conventions er bindende for rutenavn.
- Tester: pytest uten nett og nøkkel mot testsettet; spion-port for NFR-11; én Playwright-test av demoflyten hvis tid.
- Testsettet finnes: fem testpar (`01-okonomi`, `02-informatikk` (engelsk), `03-sykepleie`, `04-ingenior` (engelsk), `05-laerer`) med fasit, kanttilfeller (`kort-tekst`, `pdf-uten-tekst`, `tredje-sprak`, `ulikt-sprak`) og `synonymliste.md`; mangler `testpar.json` og ferdiginnspilte svar.
- Spørsmålene som var åpne i spinen, ble avgjort 2026-12-01: sitat kreves per forslag, omskrevet tekst, erfaringspunkt og avsnitt, ikke per setning (FR-14, FR-15, SM-2); grenseteksten i trinn 2 er «Endre CV-en eller annonsen for å lage flere.»

### UX Design Requirements

**Grunnlag og tema**
- UX-DR1: Fargetokens fra DESIGN.md (lys og mørk, `-dark`) som CSS-variabler i Tailwind 4; statusfarger bare for status og demobanner.
- UX-DR2: Typografi med system-ui-stabelen og vektene fra DESIGN.md (overskrifter og tall 900, brødtekst 500); relative enheter; brødtekst aldri under 14 px.
- UX-DR3: Avstand, radier og layout: skala 4–32 px, innholdsbredde 940 px, brytepunkt 700 px på containerbredde, flatt uten skygger, alt rundt.
- UX-DR4: Lys/mørk følger enheten, med bryter i menyen (Følg enheten, Lys, Mørk) lagret i `localStorage`.

**Navigasjon og ramme**
- UX-DR5: Toppfelt (`top-bar`) med ordmerke «Seksti-sju», kontekstpille og «Meny»; på desktop også lenkene Analyse, Historikk og Mine data (innlogget) og «Slik regnes scoren».
- UX-DR6: Fanelinje (`bottom-tab-bar`) under 700 px, fast nederst, 64 px: utlogget Analyse og Logg inn; innlogget Analyse, Historikk og Mine data; aktiv fane med farge, fet etikett og flate.
- UX-DR7: Menypanel under toppfeltet med «Slik regnes scoren», gruppen «Utseende» og «Logg inn/Logg ut»; Enter/Mellomrom åpner, Esc lukker og gir fokus tilbake; fanger ikke fokus.
- UX-DR8: Demobanner (`demo-banner`) over toppfeltet på alle skjermer i demomodus, ikke avvisbart, med teksten fra Voice and Tone.

**Analyse (inndata)**
- UX-DR9: Tekstområde (`text-area`) med etikett alltid synlig, tegnteller mot 15 000 på annonsefeltet, feil under feltet med ikon og tekst, fokus til feltet.
- UX-DR10: Filopplasting (`file-drop`) med klikk, tastatur og dra-og-slipp; viser filnavn og størrelse med «Fjern»; utlest tekst fylles i CV-feltet med hjelpeteksten «Dette leste vi ut av PDF-en. Rett det som er feil.»; mislykket opplasting beholder det som er skrevet.
- UX-DR11: Demo-skjerm i demomodus: fem kort (fagfelt, annonsetittel, språk) erstatter inndatafeltene; ikke mocket.
- UX-DR12: Feil i skjema: feil under feltet, oppsummering øverst for flere feil, fokus til første feil.

**Resultat**
- UX-DR13: Ring score (`ring-score`): 180 px, Treff- og Delvis treff-segmenter, tall midt i, «av 100», tekstalternativ «Score 58 av 100»; vises ikke uten nøkkelord.
- UX-DR14: Statistikkfliser (`stat-tile-hit/-partial/-gap`): tre like i rad også på mobil, rekkefølge Treff, Delvis treff, Ikke funnet, ikon og navn.
- UX-DR15: Klassifiseringskort (`classification-card`) som `details/summary`, åpne som standard, grupper med 0 skjules, tittel med antall; nøkkelordkort i to kolonner (én på mobil).
- UX-DR16: Nøkkelordkort (`keyword-item`) med statusmerke (`status-badge`, alltid ikon og tekst), nøkkelord, sitat og synonym ved Delvis treff; Ikke funnet med fast tekst.
- UX-DR17: Sitat (`quote`) i «», treffordet uthevet med vekt 900 og 2 px understrek i `<mark>`, uten farge; lange sitater bryter.
- UX-DR18: KI- og Kode-piller (`pill-ki` stiplet «✦ KI», `pill-kode` heldekkende «Kode») med tekstalternativ, plassert ved nøkkelordene og ved score og fliser; ingen forklaringsboks.
- UX-DR19: Gapanalysekort: nummerert liste av Ikke funnet med annonseutdrag og «Kopier gapanalysen»; uten gap tilstandskortet for suksess.
- UX-DR20: Resultatsidens komposisjon etter skissen i EXPERIENCE (desktop og 375 px), med «Endre CV og analyser på nytt», «Forbedre CV og brev», «Slik regnes scoren» og «Lagre».
- UX-DR21: Tilstandskort (`state-card`, `-success`, `-error`): ny score «58 → 65, ↑ 7 poeng» med endrede nøkkelord, «Samme nøkkelord som sist»/nye nøkkelord, ingen gap, og feil med én handling («Prøv igjen» eller «Lim inn som tekst»); inndata beholdes alltid.
- UX-DR22: Fremdriftskort for analyse («Leser CV-en», «Henter nøkkelord fra annonsen» med KI-merke, «Regner ut score» med Kode-merke), tidsstyrt i frontend; hjelpetekst om opptil 15 sekunder i normal modus; fokus og `aria-live` til resultatoverskriften.

**Forbedre (trinn 2)**
- UX-DR23: Skrivemodusvalg som radiogruppe (Foreslå forhåndsvalgt, Skriv om) med én setning hver og «Du kan bytte før hver generering.»
- UX-DR24: KI-informasjon før første generering i økten med «Forstått, lag forslag»; i demomodus «Ingenting sendes i demomodus.»
- UX-DR25: Forslagskort med nøkkelordmerke, sitat med uthevet treff og råd med «Kopier»; spørsmålskort for Ikke funnet uten «Kopier».
- UX-DR26: Før/etter-kort (Skriv om): originalsitat ved siden av omskrevet tekst, stablet på mobil; «Kopier» kopierer bare den omskrevne teksten.
- UX-DR27: Brevdisposisjon (Foreslå) og søknadsbrevutkast (Skriv om) med sitater per avsnitt og én «Kopier» for hele.
- UX-DR28: Markert setning: ⚠, teksten «Denne setningen nevner «…», som ikke står i CV-en. Behold den bare hvis det stemmer.» og partial-flate; kopieres uten markering.
- UX-DR29: Fremdrift «Lager forslag», tekst vises ikke før sitatkontrollen er ferdig; i demomodus låst Forbedre for endret CV med forklaring og «Bruk opprinnelig CV».
- UX-DR30: Grense nådd: beskjed fra Voice and Tone, handlingsknappen deaktiveres med forklaring, ingen kall.

**Konto og historikk (trinn 3)**
- UX-DR31: Registrer/logg inn med «Dette lagrer vi», samtykkeavkrysning og samme feiltekst ved feil innlogging; «Lagre» som utlogget leder til innlogging og tilbake til analysen.
- UX-DR32: Navn-ved-lagring: liten dialog med navnefelt forhåndsutfylt med stillingstittel; «Lagret som «…»» i 3 sekunder.
- UX-DR33: Historikkrad med dato, navn og score og handlingene «Åpne» og «Analyser lagret CV mot ny annonse»; tom tilstand med lenke til Analyse.
- UX-DR34: Tilbakevendende gap som liste «SQL: Ikke funnet i 3 av 5 analyser», størst først, fra to analyser; tom tilstand.
- UX-DR35: Mine data med alle lagrede CV-er og analyser og sletting; bekreftelsesdialog (modal, fokus på «Avbryt», Esc lukker) med tekstene fra Voice and Tone; «Fant ikke dette.» for andres eller manglende data.

**Felles oppførsel og tilgjengelighet**
- UX-DR36: Primær- og sekundærknapper (`button-primary`, `button-secondary`): 48 px, én primær per skjerm, ikke stille deaktivert, «Analyserer…» og ingen dobbeltklikk under kjøring.
- UX-DR37: Kopier-knapper skriver ren tekst uten sitathenvisninger og markeringer, «Kopiert» i 2 sekunder annonsert med `aria-live`.
- UX-DR38: Alle meldingstekster fra Voice and Tone i EXPERIENCE ligger i `meldinger.ts`, med du-form, kort og uten utropstegn.
- UX-DR39: Tastatur og fokus: alt uten mus, synlig 3 px fokusring, fokus til `h1` ved sidebytte, skip-lenke «Hopp til innhold», trykkflater minst 44 × 44 px.
- UX-DR40: Skjermleser og struktur: én `h1` per skjerm, `h2` for grupper, `aria-live` for dynamiske meldinger, `aria-describedby` for feil, `lang="en"` på engelsk innhold.
- UX-DR41: Responsiv uten horisontal rulling ved 375 px, 200 % zoom uten tap, `prefers-reduced-motion` respektert, mørk modus med samme kontrast.

### FR Coverage Map

| Krav | Epic | Kort |
| --- | --- | --- |
| FR-1 | Epic 2 | Lime inn stillingsannonse, tomt felt og 15 000 tegn |
| FR-2 | Epic 2 | CV som tekst eller PDF, utlest tekst før analyse |
| FR-3 | Epic 1 | Språkkontroll i kode (kanttilfellene testes i Epic 2) |
| FR-4 | Epic 1 (ferdiginnspilt) og Epic 2 (Claude) | Nøkkelordutvinning |
| FR-5 | Epic 1 | Klassifisering |
| FR-6 | Epic 1 | Score |
| FR-7 | Epic 1 | Forklaring per nøkkelord |
| FR-8 | Epic 1 | Gapanalyse |
| FR-9 | Epic 1 | «Slik regnes scoren» |
| FR-10 | Epic 1 | Endre og analysere på nytt |
| FR-11 | Epic 3 | Velge skrivemodus og KI-informasjon |
| FR-12 | Epic 3 | Forbedringsforslag og spørsmål |
| FR-13 | Epic 3 | Omskrevet tekst |
| FR-14 | Epic 3 | Brevdisposisjon og søknadsbrevutkast |
| FR-15 | Epic 3 | Sitatkontroll |
| FR-16 | Epic 3 | Kopiere tekst (gapanalysen i Epic 1) |
| FR-17 | Epic 4 | Opprette konto med samtykke |
| FR-18 | Epic 4 | Logge inn og ut |
| FR-19 | Epic 4 | Lagre analyser |
| FR-20 | Epic 4 | Historikk og gjenbruk av CV |
| FR-21 | Epic 4 | Tilbakevendende gap |
| FR-22 | Epic 4 | Se lagrede data |
| FR-23 | Epic 4 | Slette data |
| FR-24 | Epic 4 | Tilgangskontroll |
| FR-25 | Epic 1 | Starte i demomodus med banner |
| FR-26 | Epic 1 (trinn 1) og Epic 3 (trinn 2) | Testpar i demomodus |
| FR-27 | Epic 4 | Demokonto |
| FR-28 | Epic 1 | Oppsett etter README |
| NFR-1, NFR-5, NFR-8, NFR-9, NFR-10, NFR-11 | Epic 1 | Gjelder videre i alle epics |
| NFR-2, NFR-3, NFR-12 | Epic 2 (trinn 1) og Epic 3 (trinn 2) | Usikre svar, tidsavbrudd, grenser |
| NFR-4 | Epic 1 (2 s), Epic 2 (15 s), Epic 3 (fremdrift) | Responstid |
| NFR-6 | Epic 4 | Sikkerhet i trinn 3 |
| NFR-7 | Epic 1 (og test utvides i Epic 2–4) | Ingen persondata i logger |

## Epic List

### Epic 1: Sensor og student kan analysere et testpar i demomodus
Appen startes etter README uten nøkler. Man velger et testpar og ser score, klassifisering, sitater, gapanalyse og «Slik regnes scoren», og kan endre CV-en og analysere på nytt med samme nøkkelord. Inneholder oppsett av prosjektet med startmalen, appens ramme (toppfelt, fanelinje, meny, tema, demobanner), hele kjernen, feilkatalogen, testsett-adapteren og ferdiginnspilte nøkkelord. Ferdig når SM-1, SM-3 og SM-5 er nådd.
**FRs covered:** FR-3, FR-4 (ferdiginnspilt), FR-5, FR-6, FR-7, FR-8, FR-9, FR-10, FR-25, FR-26 (trinn 1), FR-28

### Epic 2: Studenten kan analysere sin egen CV mot en ekte stillingsannonse
Studenten limer inn eller laster opp egne tekster og får en ekte analyse i normal modus, med språkkontroll, tydelige feilmeldinger og grenser. Inneholder `AnthropicKlient` med promptmal og `PROMPT_VERSJON`, innspillingsskriptet, PDF-ruten, `MinneGrenser`, kanttilfellene og nøkkelsjekken ved oppstart.
**FRs covered:** FR-1, FR-2, FR-4 (Claude)

### Epic 3: Studenten kan forbedre CV-en og skrive søknadsbrev uten dikting
Studenten velger skrivemodus og får forbedringsforslag eller omskrevet tekst, og brevdisposisjon eller søknadsbrevutkast, alt sitatkontrollert, med spørsmål for nøkkelord som er Ikke funnet og kopiering. I demomodus virker begge skrivemodusene for uendret CV. Ferdig når SM-2 er nådd; deretter kan brukertesten (SM-4, SM-8) kjøres.
**FRs covered:** FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-26 (trinn 2)

### Epic 4: Studenten kan lagre analyser, følge gap over tid og slette alt
Studenten registrerer seg med samtykke, logger inn, lagrer analyser, gjenbruker lagret CV, ser tilbakevendende gap og alt som er lagret, og kan slette det. Demokontoen viser historikk i demomodus. Leveres som en helhet eller ikke i det hele tatt (PRD §9.1). Ferdig når SM-6, SM-7 og SM-9 er nådd.
**FRs covered:** FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-27

## Epic 1: Sensor og student kan analysere et testpar i demomodus

Appen startes etter README uten nøkler. Man velger et testpar og ser score, klassifisering, sitater, gapanalyse og «Slik regnes scoren», og kan endre CV-en og analysere på nytt med samme nøkkelord. Ferdig når SM-1, SM-3 og SM-5 er nådd.

### Story 1.1: Starte appen med én kommando

Som sensor,
vil jeg starte appen lokalt med én kommando uten nøkler,
slik at jeg kan vurdere den uten hjelp fra gruppen.

**Acceptance Criteria:**

**Gitt** et repo uten applikasjonskode
**Når** prosjektet settes opp
**Så** er frontend laget med `npx create-next-app@16.4.6 frontend --yes` med `cacheComponents: false` og `typescript` låst til 5.9.3, backend er et uv-prosjekt (Python 3.12) med FastAPI, og rot-`package.json` har `npm run dev` (concurrently) og `engines: node >= 20.9` (AD-1)
**Og** `next.config.ts` videresender `/api/*` til FastAPI med `rewrites` og `experimental.proxyTimeout: 90_000` (AD-2)

**Gitt** at `.env.example` er kopiert til `.env` uten endringer
**Når** `npm run dev` kjøres
**Så** starter appen i demomodus, fordi `.env.example` har `DEMO_MODE=true` og tomme hemmeligheter, og midlertidige nøkler lages (AD-14, FR-25)
**Og** `GET /api/status` svarer `{demomodus, prompt_versjon, modell}`, og bare `config.py` leser miljøvariabler (AD-6, AD-7)

**Gitt** `DEMO_MODE=false` uten gyldige nøkler
**Når** appen startes
**Så** nekter den å starte med en tydelig melding (AD-14)

**Gitt** en hvilken som helst feil i API-et
**Når** den returneres
**Så** har den formen `{"feil": [{kode, felt, detaljer}]}` med koden fra `core/feilkoder.py`, også for valideringsfeil og ukjente unntak, uten innsendte verdier (AD-15)
**Og** `frontend/lib/meldinger.ts` har en tekst per kode fra EXPERIENCE (Voice and Tone), og en test feiler hvis en kode mangler tekst (AD-15, UX-DR38)

**Gitt** at appen kjører
**Når** en forespørsel behandles
**Så** logges bare rute, metode, status, varighet og feilkode (AD-17)
**Og** `.gitignore` har `.env` og `*.db`, `.gitattributes` setter `.docs/testdata/** text eol=lf`, og en arkitekturtest feiler hvis `core/` importerer forbudte moduler (AD-3, AD-14, AD-18)

### Story 1.2: Appens ramme med navigasjon, tema og demobanner

Som student,
vil jeg ha en tydelig ramme med navigasjon og lys eller mørk modus,
slik at appen er lett å bruke på både mobil og PC.

**Acceptance Criteria:**

**Gitt** appen åpnet på 700 px eller bredere
**Når** siden vises
**Så** har toppfeltet ordmerket «Seksti-sju», lenken Analyse og «Meny» (UX-DR5)
**Og** lenker til sider som lages senere («Slik regnes scoren» i 1.10, «Logg inn» i 4.1, Historikk i 4.4, Mine data i 4.6) legges til av storyen som lager siden

**Gitt** appen åpnet under 700 px
**Når** siden vises
**Så** vises toppfeltet med «Meny»; fanelinjen (fast nederst, aktiv fane med farge, fet etikett og flate) lages først i story 4.1, når det finnes to faner, fordi den aldri skal ha én enkelt fane (UX-DR6)

**Gitt** menyen
**Når** den åpnes med Enter eller Mellomrom
**Så** vises gruppen «Utseende» (Følg enheten, Lys, Mørk), og Esc lukker og gir fokus tilbake til «Meny» (UX-DR7)
**Og** temavalget lagres i `localStorage` og overstyrer `prefers-color-scheme` (UX-DR4)

**Gitt** at `GET /api/status` sier demomodus
**Når** hvilken som helst skjerm vises
**Så** står demobanneret over toppfeltet med teksten «Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.», og det kan ikke lukkes (FR-25, UX-DR8)

**Gitt** fargene, typografien, avstandene og radiene i DESIGN.md
**Når** rammen bygges
**Så** ligger de som CSS-variabler i Tailwind 4 for lys og mørk modus, og ingen skygger brukes (UX-DR1, UX-DR2, UX-DR3)
**Og** skip-lenken «Hopp til innhold», synlig 3 px fokusring, fokus til `h1` ved sidebytte, trykkflater på minst 44 px og ingen horisontal rulling ved 375 px er på plass (UX-DR39, UX-DR40, UX-DR41, NFR-9, NFR-10)

### Story 1.3: Kanonisk tekst, fingeravtrykk og språkkontroll

Som gruppe,
vil vi at all tekst leses likt og at språket avgjøres i kode,
slik at demomodus virker på alle maskiner og CV-en aldri sendes ut for å finne språket.

**Acceptance Criteria:**

**Gitt** tekst med CRLF, BOM, NFD-tegn eller blanktegn på slutten av linjer
**Når** `core/tekst.kanoniser` kjøres
**Så** blir teksten NFC med `\n`, uten BOM og nulltegn, uten blanktegn på linjeslutt og uten tomme linjer først og sist (AD-18)

**Gitt** de samme delene
**Når** `core/fingeravtrykk.fingeravtrykk(*deler)` kalles
**Så** gir den samme SHA-256 hver gang, og ingen annen kode kaller `hashlib` (AD-18)

**Gitt** en norsk CV med engelske fagord
**Når** språket avgjøres med `core/sprak.py`
**Så** gir den `nb` (FR-3)
**Og** nynorsk gir `nb`, engelsk gir `en`, tysk gir `SPRAK_IKKE_STOTTET`, og under 30 ord gir `SPRAK_FOR_KORT` (FR-3, AD-5)

**Gitt** detektoren
**Når** appen starter
**Så** bygges den én gang med alle språk, og kjernetestene kjører uten nett og nøkkel (AD-5, NFR-11)

### Story 1.4: Klassifisering, score og gapanalyse i kjernen

Som student,
vil jeg at score og klassifisering følger en åpen regel som alltid gir samme svar,
slik at jeg kan stole på forklaringen.

**Acceptance Criteria:**

**Gitt** tabellen i FR-5
**Når** `core/klassifisering.py` klassifiserer hvert nøkkelord mot CV-teksten
**Så** gir alle radene forventet resultat, inkludert bøyning, sammensatte norske ord på minst fem bokstaver, helt ord for engelske og korte nøkkelord, og Delvis treff bare via synonymlisten (FR-5, AD-5)

**Gitt** synonymlisten
**Når** kjernen laster den
**Så** leses den som pakkeressurs fra `core/synonymer.json`, og en test sjekker at parene er like dem i `.docs/testdata/synonymliste.md` (AD-23)

**Gitt** 12 nøkkelord med 7 Treff og 1 Delvis treff
**Når** `core/score.py` regner ut
**Så** blir scoren 63, og kanttilfellene uten Delvis treff, med bare Delvis treff og med halvveis avrunding stemmer med formelen (FR-6, SM-5)

**Gitt** en klassifisert liste
**Når** gapanalysen lages
**Så** står gapene i nøkkelordlistens rekkefølge, og sitatet for hvert Treff og Delvis treff er hele setningen eller linjen der ordet står første gang, som segmenter med treffordet uthevet (FR-7, FR-8, AD-21)
**Og** `samme_nokkelord(a, b, sprak, med_synonymer)` er symmetrisk og uten sammensetningsregelen (AD-5)

### Story 1.5: Testsettet og ferdiginnspilte nøkkelord

Som sensor,
vil jeg velge blant fem testpar med faste nøkkelord,
slik at jeg kan se analysen uten nøkkel og få samme resultat hver gang.

**Acceptance Criteria:**

**Gitt** de fem testparene i `.docs/testdata/`
**Når** testsettet tas i bruk
**Så** har hvert testpar en `testpar.json` med `{id, fagfelt, stillingstittel, sprak}`, og `adapters/testsett.py` er eneste kode som leser mappen, gjennom `kanoniser` (AD-8)
**Og** språkmodellporten defineres i `adapters/sprakmodell/port.py` med `hent_nokkelord`, `generer` og `har_svar`, og `DemoKlient` implementerer den; `har_svar` gir `false` så lenge det ikke finnes ferdiginnspilte trinn 2-svar (AD-6, AD-7)

**Gitt** at det ennå ikke finnes noen API-nøkkel
**Når** ferdiginnspilte nøkkelord lages for Epic 1
**Så** skrives de for hånd fra fasiten for hvert testpar, i samme form som portens `NokkelordSvar` (`stillingstittel`, `nokkelord`), og lagres i `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json`; de byttes ut med ekte innspilte svar i Epic 2 (AD-6, AD-8)
**Og** en test fingeravtrykker testparene lest fra disk og sjekker at svarfilene finnes (AD-18)

**Gitt** demomodus
**Når** `DemoKlient.hent_nokkelord` får en stillingsannonse fra et testpar
**Så** returnerer den det ferdiginnspilte svaret, og en ukjent annonse gir `BARE_TESTPAR` (AD-7, FR-26)

**Gitt** demomodus
**Når** `GET /api/demo/testpar` kalles
**Så** returneres `[{id, fagfelt, stillingstittel, sprak, cv, annonse}]` uten fasit, og i normal modus gir ruten `IKKE_FUNNET` (AD-8)

### Story 1.6: Analyse-API-et

Som student,
vil jeg få hele analysen fra ett kall,
slik at resultatsiden viser riktige tall uten å regne selv.

**Acceptance Criteria:**

**Gitt** en CV og en stillingsannonse fra et testpar
**Når** `POST /api/analyse` kalles
**Så** går analysen i rekkefølgen kanonisering → språk for begge tekster → nøkkelord → klassifisering → score, og svaret er et `AnalyseResultat` med `stillingstittel`, nøkkelord med `indeks`, klassifisering, sitat, synonym og annonsesitat, `score`, `fordeling`, `gap`, `merknader`, `nokkelord_token`, `nokkelord_gjenbrukt` og `trinn2_tilgjengelig` (AD-21)

**Gitt** at CV og annonse har ulike språk
**Når** analysen kjøres
**Så** returneres `SPRAK_ULIKT` med `detaljer: {cv, annonse}`, og ingen nøkkelord hentes (FR-3)

**Gitt** de fem testparene
**Når** analysen kjøres med ferdiginnspilte svar
**Så** finner gapanalysen minst 4 av 5 gap i fasiten per testpar, sammenlignet etter regelen i PRD §7, med høyst ett falskt gap per testpar (SM-1, SM-C1)
**Og** samme testpar gir samme resultat hver gang og svarer på under 2 sekunder i demomodus (NFR-1, NFR-4, FR-26)

**Gitt** en spion-port i stedet for språkmodellen
**Når** analysen kjøres
**Så** får `hent_nokkelord` aldri CV-teksten (NFR-11)
**Og** en test analyserer en kjent CV og finner ingen setning fra den i loggutskriften (NFR-7, AD-17)

**Gitt** at klienten sender `nokkelord` og et gyldig `nokkelord_token` for samme annonse
**Når** analysen kjøres på nytt
**Så** gjenbrukes nøkkelordene uten kall til porten, og et ugyldig token gir nye nøkkelord (AD-9)
**Og** med `forrige_cv` fylles `endring` med forrige og ny score og hvilke nøkkelord som endret status (AD-21, FR-10)

**Gitt** Pydantic-modellene i `api/skjema.py`
**Når** `npm run typer` kjøres
**Så** genereres `frontend/lib/api-typer.ts` med `openapi-typescript`, og frontend bruker bare de genererte typene, aldri håndskrevne (AD-16)

### Story 1.7: Velge testpar og se fremdrift

Som sensor,
vil jeg velge et testpar og se at analysen jobber,
slik at jeg forstår hva appen gjør.

**Acceptance Criteria:**

**Gitt** demomodus
**Når** Analyse åpnes
**Så** vises Demo-skjermen med fem kort (fagfelt, stillingstittel, språk) i stedet for inndatafeltene (UX-DR11, FR-26)

**Gitt** at et testpar velges
**Når** analysen startes
**Så** poster frontend testparets tekster til `/api/analyse` som i normal modus, og fremdriftskortet viser «Leser CV-en», «Henter nøkkelord fra annonsen» med KI-merke og «Regner ut score» med Kode-merke, tidsstyrt i frontend (UX-DR22, AD-8)
**Og** når resultatet er klart, navigeres det til Resultat-ruten, som i denne storyen har overskriften «Slik treffer CV-en din annonsen» og scoren som tall, og fokus og en `aria-live`-melding flyttes til overskriften; resten av resultatsiden bygges i story 1.8 (UX-DR22, UX-DR40)

**Gitt** økten
**Når** analysen er fullført
**Så** ligger tekstene, resultatet og `nokkelord_token` i `AnalyseKontekst`, som bare endres gjennom én `useReducer` med navngitte handlinger, og ingenting skrives til nettleserlagring (AD-9)
**Og** oppdatering av siden avslutter økten uten feilmelding (FR-10)

**Gitt** en feil fra API-et
**Når** den vises
**Så** vises tilstandskortet for feil med teksten fra `meldinger.ts` og én handling, og inndata beholdes (UX-DR21, AD-15)
**Og** knappen viser «Analyserer…» og kan ikke trykkes to ganger under kjøring (UX-DR36)

### Story 1.8: Resultatsiden

Som student,
vil jeg se nøkkelord for nøkkelord hvorfor CV-en treffer eller ikke,
slik at jeg vet hva jeg må fremheve eller skaffe meg.

**Acceptance Criteria:**

**Gitt** et analyseresultat
**Når** Resultat vises
**Så** vises scoren som ring med tekstalternativet «Score 58 av 100» og tre fliser i rekkefølgen Treff, Delvis treff, Ikke funnet, også i rad på mobil (FR-6, UX-DR13, UX-DR14)
**Og** uten nøkkelord vises ingen ring, men feilteksten for `INGEN_NOKKELORD` (FR-6)

**Gitt** nøkkelordene
**Når** de vises
**Så** grupperes de i sammenleggbare klassifiseringskort (`details/summary`, åpne som standard, tomme grupper skjult, antall i tittelen) med nøkkelordkort i to kolonner over 700 px og én under (UX-DR15)
**Og** hvert nøkkelordkort viser statusmerke med ikon og tekst, sitatet med treffordet i `<mark>` med vekt og understrek, synonymet ved Delvis treff og fast tekst ved Ikke funnet (FR-7, UX-DR16, UX-DR17, NFR-10)

**Gitt** resultatet
**Når** opphavet vises
**Så** står «✦ KI» ved nøkkelordene og «Kode» ved score og fliser, med tekstalternativ og uten forklaringsboks (UX-DR18)

**Gitt** gap
**Når** gapanalysen vises
**Så** er den en nummerert liste med annonseutdrag og «Kopier gapanalysen», som kopierer ren tekst og blir «Kopiert» i 2 sekunder med `aria-live` (FR-8, FR-16, UX-DR19, UX-DR37)
**Og** uten gap vises tilstandskortet «✓ Ingen gap. Alle nøkkelordene fra stillingsannonsen er funnet i CV-en» (FR-8, UX-DR21)

**Gitt** et engelsk testpar
**Når** Resultat vises
**Så** har nøkkelord og sitater `lang="en"`, og resten av grensesnittet er på norsk (NFR-8, UX-DR40)
**Og** siden følger skissen i EXPERIENCE for desktop og 375 px uten horisontal rulling, og frontend søker aldri i tekst for å utheve (UX-DR20, AD-4)

### Story 1.9: Endre CV-en og analysere på nytt

Som student,
vil jeg endre CV-en og se hvordan scoren endrer seg mot de samme nøkkelordene,
slik at jeg vet at endringen skyldes CV-en.

**Acceptance Criteria:**

**Gitt** et resultat
**Når** studenten trykker «Endre CV og analyser på nytt»
**Så** vises Analyse med CV-teksten forhåndsutfylt og annonsen beholdt, også for et testpar i demomodus (FR-10, FR-26)

**Gitt** uendret annonse
**Når** den nye analysen kjøres
**Så** sender frontend nøkkelordene, `nokkelord_token` og `forrige_cv`, nøkkelordene gjenbrukes, og skjermen sier «Samme nøkkelord som sist» (FR-10, AD-9, AD-21)
**Og** tilstandskortet viser «Forrige analyse 58 → Ny analyse 65, ↑ 7 poeng» og hvilke nøkkelord som endret status, med tall fra `endring` (UX-DR21, AD-4)

**Gitt** endret annonse
**Når** analysen kjøres
**Så** tømmes tokenet (`annonse_endret`), nye nøkkelord hentes, og skjermen sier det (AD-9)

### Story 1.10: «Slik regnes scoren»

Som student,
vil jeg lese hvordan scoren regnes ut,
slik at jeg forstår at den er verktøyets egen regel og ikke et ekte ATS.

**Acceptance Criteria:**

**Gitt** appen
**Når** denne storyen er ferdig
**Så** har toppfeltet (desktop), menyen og Resultat lenken «Slik regnes scoren» (UX-DR5, UX-DR7)

**Gitt** lenken
**Når** «Slik regnes scoren» åpnes
**Så** vises de tre klassifiseringene, formelen og et regneeksempel, og teksten sier tydelig at scoren er verktøyets egen regel, og at ekte ATS-er er ulike og ikke offentlige (FR-9)
**Og** siden forklarer hva KI- og Kode-merkene betyr (UX-DR18)
**Og** tilbake fra siden beholder økten (AD-9)

### Story 1.11: README og sensortest

Som sensor,
vil jeg ha en README jeg kan følge alene,
slik at jeg får appen i gang i demomodus på en maskin uten gruppens nøkler.

**Acceptance Criteria:**

**Gitt** en ren maskin med bare uv og Node 20.9 eller nyere
**Når** README følges
**Så** beskriver den installasjon, `uv sync`, `npm install`, kopiering av `.env.example`, `npm run dev` og demomodus uten nøkler, og en plass for normal modus med egen nøkkel (FR-28)
**Og** `.env.example` lister alle miljøvariabler med tomme plassholdere, og ingen nøkler ligger i repoet (FR-28, NFR-5)

**Gitt** en person utenfor gruppen
**Når** personen starter appen etter README
**Så** ser personen resultatet for alle fem testparene uten hjelp, og resultatet av testen noteres (SM-3)
**Og** hvis tiden tillater, kjører én Playwright-test demoflyten fra testparvalg til resultat

## Epic 2: Studenten kan analysere sin egen CV mot en ekte stillingsannonse

Studenten limer inn eller laster opp egne tekster og får en ekte analyse i normal modus, med språkkontroll, tydelige feilmeldinger og grenser. Bygger på kjernen og resultatsiden fra Epic 1.

### Story 2.1: Ekte nøkkelord fra Claude

Som student,
vil jeg at nøkkelordene hentes fra min egen stillingsannonse,
slik at analysen gjelder stillingen jeg faktisk søker på.

**Acceptance Criteria:**

**Gitt** normal modus med `ANTHROPIC_API_KEY`
**Når** `AnthropicKlient.hent_nokkelord` kalles
**Så** brukes `claude-haiku-5-5` med `client.messages.parse(output_format=NokkelordSvar)` og promptmalen i `adapters/sprakmodell/prompter/` med `PROMPT_VERSJON`, og bare stillingsannonsen sendes (FR-4, AD-6, NFR-11)
**Og** klienten er laget med `timeout=30` og `max_retries=0`, og `effort` og `max_tokens` er konstanter i adapteren (startverdier `low` og 4 000) (AD-6)

**Gitt** promptmalen
**Når** den skrives
**Så** ber den om 10–15 nøkkelord på annonsens språk, 1–3 ord i grunnform slik de står i en CV, myke ferdigheter bare som korte ord, og stillingstittelen (FR-4)

**Gitt** svaret
**Når** det behandles
**Så** fjernes duplikater med Treff-regelen før indeksene settes, 1–9 nøkkelord gir `merknader: ["FA_NOKKELORD"]` og 0 gir `INGEN_NOKKELORD` (FR-4, FR-6, AD-21)

**Gitt** et svar uten forventet form, eller `stop_reason` `refusal`, `max_tokens` eller `model_context_window_exceeded`
**Når** servicen får det
**Så** prøves det én gang til innenfor budsjettet på 2 kall i én felles hjelpefunksjon i `services/`, og deretter returneres `UGYLDIG_SVAR` uten halvferdig score (NFR-2, AD-20)
**Og** tidsavbrudd etter 30 sekunder gir `TIDSAVBRUDD` uten nytt forsøk, og studenten kan prøve igjen (NFR-3, AD-20)
**Og** testene bruker en falsk klient og kjører uten nøkkel og nett (NFR-1)

### Story 2.2: Spille inn ekte svar for testsettet

Som gruppe,
vil vi spille inn ekte svar fra Claude for testparene,
slik at demomodus og testene bruker det språkmodellen faktisk svarer.

**Acceptance Criteria:**

**Gitt** en gyldig API-nøkkel
**Når** `backend/scripts/spill_inn.py` kjøres
**Så** kjøres `AnthropicKlient` over de fem testparene, og svarene lagres som JSON i `.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json` i samme form som `DemoKlient` leser, og erstatter de håndskrevne svarene fra story 1.5 (AD-8)

**Gitt** de innspilte svarene
**Når** testene fra story 1.6 kjøres
**Så** finner gapanalysen fortsatt minst 4 av 5 gap per testpar med høyst ett falskt gap, ellers justeres promptmalen, versjonen økes og svarene spilles inn på nytt (SM-1, SM-C1, FR-4)

**Gitt** de innspilte svarene
**Når** gruppen kontrollerer dem manuelt mot fasiten
**Så** noteres funnene, responstiden i normal modus (mål: innen 15 sekunder) og eventuelle justeringer av `effort` og `max_tokens` (PRD §7, NFR-4, AD-6)
**Og** README beskriver normal modus med egen nøkkel i `.env` (FR-28)

### Story 2.3: Lime inn egne tekster

Som student,
vil jeg lime inn stillingsannonsen og CV-en min og få tydelig beskjed når noe er galt,
slik at jeg kommer videre uten å miste det jeg har skrevet.

**Acceptance Criteria:**

**Gitt** normal modus
**Når** Analyse åpnes
**Så** vises tekstområder for annonse og CV med synlige etiketter, hjelpeteksten «Lim inn hele annonsen.» og tegnteller mot 15 000 på annonsefeltet (FR-1, UX-DR9)

**Gitt** et tomt felt, eller et felt med bare blanktegn
**Når** studenten trykker «Analyser»
**Så** vises `TOM_TEKST` under riktig felt med ikon og tekst, en oppsummering øverst ved flere feil, og fokus flyttes til første feil (FR-1, UX-DR12, AD-15)
**Og** knappen er ikke stille deaktivert (UX-DR36)

**Gitt** en annonse over 15 000 tegn
**Når** analysen startes
**Så** avviser backend den med `ANNONSE_FOR_LANG`, sjekket i services og ikke med Pydantic-lengde (FR-1, AD-15)

**Gitt** kanttilfellene `ulikt-sprak`, `tredje-sprak` og `kort-tekst` i `.docs/testdata/kanttilfeller/`
**Når** de analyseres
**Så** gir de `SPRAK_ULIKT`, `SPRAK_IKKE_STOTTET` og `SPRAK_FOR_KORT` med tekstene fra EXPERIENCE, uten kall til språkmodellen, og begge tekstene beholdes (FR-3, UJ-2)

**Gitt** demomodus
**Når** noen poster egne tekster til `/api/analyse`
**Så** gir det `BARE_TESTPAR` med teksten «I demomodus kan du bare analysere testparene. Velg et av dem.» (FR-26)

### Story 2.4: Laste opp CV-en som PDF

Som student,
vil jeg laste opp CV-en som PDF og se teksten appen leste,
slik at jeg slipper å kopiere den og kan rette feil før analysen.

**Acceptance Criteria:**

**Gitt** filopplastingen på Analyse
**Når** studenten velger en PDF med klikk, tastatur eller dra-og-slipp
**Så** sendes den til `POST /api/cv/pdf`, og den utleste teksten fylles i CV-feltet med hjelpeteksten «Dette leste vi ut av PDF-en. Rett det som er feil.» (FR-2, AD-22, UX-DR10)
**Og** filnavn og størrelse vises med «Fjern» (UX-DR10)

**Gitt** en fil over 5 MB eller en fil som ikke starter med `%PDF-`
**Når** den lastes opp
**Så** gir den `PDF_UGYLDIG` med teksten «Bare PDF-filer under 5 MB kan lastes opp.», og det studenten allerede har skrevet, beholdes (FR-2, AD-22)

**Gitt** kanttilfellet `pdf-uten-tekst`
**Når** det lastes opp
**Så** gir det `PDF_UTEN_TEKST` med teksten om skannet PDF og handlingen «Lim inn som tekst» (FR-2, AD-22, UX-DR21)

**Gitt** en opplastet PDF
**Når** den behandles
**Så** leses den i biter, lagres aldri på disk og logges aldri, og `python-multipart` står i avhengighetene (AD-22, AD-17, NFR-7)

### Story 2.5: Grenser mot misbruk

Som gruppe,
vil vi at ingen kan bruke opp budsjettet hos Anthropic,
slik at appen virker hele prosjektet ut innenfor forbrukstaket.

**Acceptance Criteria:**

**Gitt** normal modus
**Når** appen starter
**Så** velges `MinneGrenser`, og i demomodus `IngenGrenser`, uten at grensekoden vet hvilken modus den kjører i (AD-10, AD-7)

**Gitt** 20 kall til språkmodellen innen en time fra samme `request.client.host`
**Når** kall nummer 21 forsøkes
**Så** avvises det med `GRENSE_TIME` uten kall til språkmodellen, og en automatisk test viser det (NFR-12, AD-10)
**Og** hvert kall, også nye forsøk, reserveres før det gjøres, atomisk under én lås, og videresendingshoder leses aldri (AD-10)

**Gitt** at grensen er nådd
**Når** Analyse vises
**Så** står beskjeden «Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen.», og «Analyser» er deaktivert med forklaring (UX-DR30)

## Epic 3: Studenten kan forbedre CV-en og skrive søknadsbrev uten dikting

Studenten velger skrivemodus og får forbedringsforslag eller omskrevet tekst, og brevdisposisjon eller søknadsbrevutkast, alt sitatkontrollert, med spørsmål for nøkkelord som er Ikke funnet og kopiering. I demomodus virker begge skrivemodusene for uendret CV. Ferdig når SM-2 er nådd; deretter kan brukertesten (SM-4, SM-8) kjøres.

> **Avgjort 2026-12-01:** (1) Sitat kreves per forbedringsforslag, omskrevet tekst, erfaringspunkt og avsnitt, ikke per setning (FR-14, FR-15, SM-2); gjelder story 3.1 og 3.3. (2) Grenseteksten i trinn 2 er «Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.»; gjelder story 3.4.

### Story 3.1: Sitatkontroll og spørsmål i kjernen

Som student,
vil jeg at ingenting fra språkmodellen vises før det er kontrollert mot CV-en min,
slik at jeg kan stå inne for alt jeg sender.

**Acceptance Criteria:**

**Gitt** et `Trinn2Svar` med sitater
**Når** `core/sitatkontroll.py` kontrollerer det mot den kanoniske CV-en
**Så** godkjennes et sitat bare når det står ordrett i CV-en, der forskjeller i mellomrom og linjeskift ikke regnes som avvik (FR-15, AD-11)

**Gitt** et forslag eller en omskrevet tekst som nevner et nøkkelord som er Ikke funnet etter Treff-regelen
**Når** det kontrolleres
**Så** forkastes det (FR-13, AD-11)
**Og** en setning i søknadsbrevutkastet som nevner et slikt nøkkelord, får `markert_nokkelord` i stedet for å forkastes (FR-14, AD-11)

**Gitt** nøkkelord som er Ikke funnet
**Når** `core/sporsmal.py` kjøres
**Så** lages ett spørsmål per nøkkelord som `{type: "sporsmal", nokkelord_indeks}`, uten sitat og uten tekst fra språkmodellen (FR-12, FR-13, AD-11)

**Gitt** Pydantic-modellene for trinn 2
**Når** de defineres i `api/skjema.py`
**Så** krever de minst ett sitat per forbedringsforslag, omskrevet tekst, erfaringspunkt og avsnitt, og søknadsbrevutkastet er `avsnitt[].setninger[]` (AD-11)
**Og** kjernetestene dekker godkjente sitater, oppdiktede sitater, Ikke funnet-ord og markering, uten nett og nøkkel (SM-2)

### Story 3.2: Forbedringsforslag og brevdisposisjon (Foreslå)

Som student,
vil jeg få konkrete råd om hva jeg bør endre i CV-en og en disposisjon for søknadsbrevet,
slik at jeg kan skrive selv med god hjelp.

**Acceptance Criteria:**

**Gitt** et resultat
**Når** studenten trykker «Forbedre CV og brev»
**Så** vises Forbedre med skrivemodusvalget som radiogruppe, Foreslå forhåndsvalgt, og hjelpeteksten «Du kan bytte før hver generering.» (FR-11, UX-DR23)

**Gitt** første generering i økten
**Når** studenten trykker «Lag forslag»
**Så** vises informasjonen om at CV-en og annonsen sendes til språkmodellen, med modellnavnet fra `GET /api/status`, og knappen «Forstått, lag forslag»; i demomodus står «Ingenting sendes i demomodus.» (FR-11, UX-DR24)
**Og** valget lagres i `AnalyseKontekst` som `ki_info_bekreftet` for resten av økten (AD-9)

**Gitt** Foreslå
**Når** `POST /api/forbedre` kalles med `{cv, annonse, nokkelord, nokkelord_token, skrivemodus: "foresla"}`
**Så** kjører servicen samme løp som analysen og ett `generer`-kall, sitatkontrollen kjøres, og svaret har høyst 8 forbedringsforslag med nøkkelord og sitat, spørsmål for Ikke funnet og en brevdisposisjon med innledning, motivasjon, relevant erfaring og avslutning (FR-12, FR-14, AD-20)
**Og** klassifisering, score eller sitater fra klienten tas aldri imot, og ugyldig token gir `NOKKELORD_UGYLDIG` (AD-9, AD-20)

**Gitt** normal modus med `ANTHROPIC_API_KEY`
**Når** `AnthropicKlient.generer` kalles med `skrivemodus: "foresla"`, CV, annonse og klassifiserte nøkkelord
**Så** gjøres ett kall til `claude-haiku-5-5` med `client.messages.parse(output_format=<Pydantic-modell>)`, som returnerer alt for skrivemodusen som `Trinn2Svar`, og `effort` og `max_tokens` er konstanter i adapteren (startverdier `low` og 16 000), med `timeout=30` og `max_retries=0` (AD-6)
**Og** promptmalen for Foreslå ligger i `adapters/sprakmodell/prompter/` under `PROMPT_VERSJON` og ber om høyst 8 forbedringsforslag med nøkkelord og ordrette sitater fra CV-en, og en brevdisposisjon, på CV-ens og annonsens språk, uten ny erfaring og uten spørsmål for Ikke funnet, som lages i kjernen (FR-12, FR-14, NFR-8, AD-11)
**Og** `har_svar` gir `true` i `AnthropicKlient` (AD-6)

**Gitt** et svar fra `generer` uten forventet form, `stop_reason` `refusal`, `max_tokens` eller `model_context_window_exceeded`, eller et tidsavbrudd
**Når** servicen får det
**Så** brukes samme hjelpefunksjon og budsjett på 2 kall som for analysen, med `UGYLDIG_SVAR` når budsjettet er brukt opp, og `TIDSAVBRUDD` uten nytt forsøk (NFR-2, NFR-3, AD-20)
**Og** testene for `generer` bruker en falsk klient og kjører uten nøkkel og nett (NFR-1)

**Gitt** at sitatkontrollen feiler
**Når** budsjettet på 2 kall er brukt opp
**Så** returneres `SITATKONTROLL_FEILET` med teksten «Vi klarte ikke å lage tekst som holder seg til CV-en din. Prøv igjen.» (FR-15, AD-20)

**Gitt** svaret
**Når** Forbedre viser det
**Så** vises forslagskort med nøkkelordmerke, sitat med uthevet treff og råd, og spørsmålskort uten «Kopier», og fremdriften «Lager forslag» vises til sitatkontrollen er ferdig (UX-DR25, UX-DR29)
**Og** ferdiginnspilte Foreslå-svar for de fem testparene er spilt inn med `spill_inn.py`, slik at Foreslå virker i demomodus (FR-26, AD-7)

### Story 3.3: Omskrevet tekst og søknadsbrevutkast (Skriv om)

Som student,
vil jeg få omskrevet tekst og et utkast til søknadsbrev som bygger på CV-en min,
slik at jeg har noe å redigere videre i.

**Acceptance Criteria:**

**Gitt** Skriv om
**Når** `POST /api/forbedre` kalles med `skrivemodus: "skriv_om"`
**Så** returnerer ett `generer`-kall omskrevne tekster, spørsmål for Ikke funnet og et søknadsbrevutkast, alt etter sitatkontrollen (FR-13, FR-14, AD-20)
**Og** omskrevet tekst kan inneholde Treff og Delvis treff, et Delvis treff kan skrives om til nøkkelordets eksakte form, og tekst med Ikke funnet-ord forkastes (FR-13)

**Gitt** normal modus med `ANTHROPIC_API_KEY`
**Når** `AnthropicKlient.generer` kalles med `skrivemodus: "skriv_om"`
**Så** brukes samme kall, innstillinger og feilhåndtering som for Foreslå i story 3.2 (AD-6, AD-20)
**Og** promptmalen for Skriv om ligger i `adapters/sprakmodell/prompter/` under `PROMPT_VERSJON` og ber om omskrevne tekster med ordrett sitat fra CV-en og et søknadsbrevutkast som `avsnitt[].setninger[]` med sitater per avsnitt, på CV-ens og annonsens språk, i nøytral og profesjonell tone, uten ny erfaring, uten Ikke funnet-ord i omskrevet tekst og uten spørsmål for Ikke funnet (FR-13, FR-14, NFR-8, AD-11)
**Og** testene bruker en falsk klient og kjører uten nøkkel og nett (NFR-1)

**Gitt** omskrevne tekster
**Når** de vises
**Så** står originalsitatet ved siden av den omskrevne teksten, stablet på mobil, i før/etter-kort (FR-13, UX-DR26)

**Gitt** søknadsbrevutkastet
**Når** det vises
**Så** viser hvert avsnitt sitatene det bygger på, og setninger med `markert_nokkelord` vises med ⚠, teksten «Denne setningen nevner «…», som ikke står i CV-en. Behold den bare hvis det stemmer.» og partial-flate (FR-14, UX-DR27, UX-DR28)
**Og** tonen er nøytral og profesjonell, uten tonevalg (FR-14)
**Og** ferdiginnspilte Skriv om-svar for de fem testparene er spilt inn, slik at begge skrivemodusene virker i demomodus (FR-26)

### Story 3.4: Kopiere, grenser og demolås i trinn 2

Som student,
vil jeg kopiere teksten jeg vil bruke og forstå når jeg ikke kan lage flere forslag,
slik at jeg kan jobbe videre i mitt eget dokument.

**Acceptance Criteria:**

**Gitt** forbedringsforslag, omskrevne tekster, brevdisposisjon eller søknadsbrevutkast
**Når** studenten trykker «Kopier»
**Så** kopieres ren tekst uten sitathenvisninger og markeringer (for før/etter-kort bare den omskrevne teksten), og knappen blir «Kopiert» i 2 sekunder med `aria-live`; ingenting kan lastes ned (FR-16, UX-DR37)

**Gitt** normal modus og tre genereringer for samme annonse og CV
**Når** en fjerde forsøkes
**Så** avvises den med `GRENSE_TRINN2` før kall til språkmodellen, reservasjonen gis ikke tilbake ved feil, og «Lag forslag» er deaktivert med forklaring (NFR-12, AD-10, UX-DR30)
**Og** forklaringen er «Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.» (UX-DR30)

**Gitt** demomodus og en endret CV
**Når** Forbedre åpnes
**Så** er Forbedre låst ut fra `trinn2_tilgjengelig`, med forklaring og lenken «Bruk opprinnelig CV», og frontend sammenligner aldri tekster selv (FR-26, AD-7, UX-DR29)

**Gitt** de fem testparene i begge skrivemodusene
**Når** den automatiske testen kjøres med ferdiginnspilte svar
**Så** står 100 % av sitatene ordrett i CV-en, og ingen omskrevet tekst inneholder et nøkkelord som er Ikke funnet (SM-2)

## Epic 4: Studenten kan lagre analyser, følge gap over tid og slette alt

Studenten registrerer seg med samtykke, logger inn, lagrer analyser, gjenbruker lagret CV, ser tilbakevendende gap og alt som er lagret, og kan slette det. Demokontoen viser historikk i demomodus. Leveres som en helhet eller ikke i det hele tatt (PRD §9.1): påbegynnes bare hvis Epic 3 er ferdig innen fristen. Ferdig når SM-6, SM-7 og SM-9 er nådd.

### Story 4.1: Opprette konto med samtykke

Som student,
vil jeg opprette en konto etter å ha lest hva som lagres,
slik at jeg bestemmer selv om dataene mine lagres.

**Acceptance Criteria:**

**Gitt** en utlogget student
**Når** denne storyen er ferdig
**Så** har menyen «Logg inn», og under 700 px vises fanelinjen fast nederst med Analyse og Logg inn, med aktiv fane i farge, fet etikett og flate (UX-DR6, UX-DR7)

**Gitt** «Logg inn» og «Opprett konto»
**Når** registreringssiden vises
**Så** står overskriften «Dette lagrer vi», teksten fra EXPERIENCE og avkrysningen «Jeg har lest dette og samtykker.» (FR-17, UX-DR31)

**Gitt** e-post, passord og samtykke
**Når** `POST /api/konto` kalles
**Så** opprettes kontoen med bcrypt-hash av passordet (høyst 72 byte) og samtykketidspunkt, og bare tabellen for konto lages i denne storyen (FR-17, AD-12, AD-13, NFR-6)
**Og** uten `samtykke: true` gir det `SAMTYKKE_MANGLER`, og en e-post som finnes, gir `EPOST_I_BRUK` (FR-17, AD-13)

**Gitt** lagringsadapteren
**Når** den opprettes
**Så** er den eneste kode som bruker SQLAlchemy, og en arkitekturtest sjekker det (AD-12)
**Og** det finnes ingen Feide- eller Google-innlogging, e-postbekreftelse eller tilbakestilling av passord (FR-17)

### Story 4.2: Logge inn og ut

Som student,
vil jeg logge inn og ut,
slik at bare jeg har tilgang til det jeg har lagret.

**Acceptance Criteria:**

**Gitt** riktig e-post og passord
**Når** `POST /api/konto/logg-inn` kalles
**Så** settes en JWT (HS256, 7 dagers utløp) i en httpOnly-cookie med `SameSite=Strict`, og frontend ser aldri tokenet (FR-18, AD-13)

**Gitt** feil e-post eller feil passord
**Når** innlogging forsøkes
**Så** gis `FEIL_INNLOGGING` med samme tekst, «Feil e-post eller passord.», uansett hva som var feil (FR-18)

**Gitt** en innlogget student
**Når** appen viser rammen
**Så** spør frontend `GET /api/konto/meg`, menyen viser «Logg ut» i stedet for «Logg inn», og fanelinjen viser Analyse; Historikk og Mine data legges til i toppfeltet og fanelinjen av story 4.4 og 4.6 (FR-18, UX-DR5, UX-DR6, UX-DR7)
**Og** én avhengighet i `api/avhengigheter.py` leser cookien, sjekker at kontoen finnes og gir `konto_id`, ellers `IKKE_INNLOGGET` (AD-13)

**Gitt** innlogging, registrering eller utlogging
**Når** de gjøres
**Så** brukes `fetch` og klientnavigasjon uten full sideinnlasting, slik at økten i `AnalyseKontekst` beholdes (AD-9)
**Og** `POST /api/konto/logg-ut` sletter cookien (AD-13)

### Story 4.3: Lagre en analyse

Som student,
vil jeg lagre en analyse med navn, sammen med tekst fra trinn 2,
slik at jeg kan komme tilbake til den senere.

**Acceptance Criteria:**

**Gitt** en innlogget student på Resultat eller Forbedre
**Når** studenten trykker «Lagre»
**Så** vises en dialog med navnefelt forhåndsutfylt med stillingstittelen, og etter lagring står «Lagret som «…»» i 3 sekunder (FR-19, UX-DR32)

**Gitt** en utlogget student
**Når** studenten trykker «Lagre»
**Så** ledes studenten til Registrer / logg inn og tilbake til analysen, som fortsatt finnes i økten (UX-DR31, AD-9)

**Gitt** lagringen
**Når** `POST /api/analyser` kalles med `{navn, cv, annonse, nokkelord, nokkelord_token, lagret_cv_id?, trinn2?}`
**Så** sjekker serveren tokenet, regner analysen på nytt i kjernen og lagrer sitt eget `AnalyseResultat`, og trinn 2-tekst kontrolleres på nytt og avvises med `SITATKONTROLL_FEILET` hvis den ikke består (FR-19, AD-19)
**Og** tabellene for lagret CV og analyse lages i denne storyen, hver analyse peker på én lagret CV, og en lagret CV gjenbrukes bare når teksten er lik (AD-19)

**Gitt** at samme analyse lagres på nytt i økten
**Når** `AnalyseKontekst` har `analyse_id`
**Så** oppdateres raden med `PUT /api/analyser/{id}` i stedet for å lage en ny (AD-19)

**Gitt** lagrede data
**Når** databasefeltene leses direkte
**Så** kan ingen setning fra CV-en, stillingsannonsen eller resultatet leses, fordi alt innhold er kryptert med Fernet og `ENCRYPTION_KEY` (FR-19, NFR-6, AD-12)

### Story 4.4: Historikk og gjenbruk av lagret CV

Som student,
vil jeg se analysene jeg har lagret og bruke en lagret CV mot en ny annonse,
slik at jeg slipper å laste opp CV-en hver gang.

**Acceptance Criteria:**

**Gitt** en innlogget student med lagrede analyser
**Når** Historikk åpnes
**Så** vises én rad per analyse med dato, navn og score og handlingene «Åpne» og «Analyser lagret CV mot ny annonse» (FR-20, UX-DR33)
**Og** Historikk ligger i toppfeltet og fanelinjen for innloggede (UX-DR5, UX-DR6)
**Og** uten lagrede analyser vises «Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»» med lenke til Analyse (UX-DR33)

**Gitt** «Åpne»
**Når** en lagret analyse vises
**Så** vises det lagrede øyeblikksbildet uendret på resultatsiden (AD-19)

**Gitt** «Analyser lagret CV mot ny annonse»
**Når** studenten velger det
**Så** henter frontend teksten med `GET /api/cver/{id}` og fyller CV-feltet, og analysen kjøres som vanlig uten `lagret_cv_id` i trinn 1 (FR-20, AD-19)
**Og** engelsk innhold i historikken har `lang="en"` ut fra lagret `sprak` (UX-DR40)

### Story 4.5: Tilbakevendende gap

Som student,
vil jeg se hvilke gap som går igjen på tvers av søknadene mine,
slik at jeg vet hva jeg bør lære eller skaffe meg erfaring med.

**Acceptance Criteria:**

**Gitt** minst to lagrede analyser
**Når** `GET /api/gap` kalles
**Så** returneres nøkkelord som er Ikke funnet i minst to analyser, med antall, sammenlignet med `samme_nokkelord(..., med_synonymer=False)` og bare innenfor samme språk, slik at «SQL» og «sql» er samme gap (FR-21, AD-5)

**Gitt** listen
**Når** den vises i Historikk
**Så** står det for eksempel «SQL: Ikke funnet i 3 av 5 analyser», størst først, og gruppen vises med teksten fra den nyeste analysen (FR-21, UX-DR34)
**Og** med færre enn to analyser står «Gap som går igjen vises her når du har lagret to analyser.» (UX-DR34)

### Story 4.6: Se og slette lagrede data

Som student,
vil jeg se alt som er lagret om meg og kunne slette det,
slik at jeg har kontroll over dataene mine.

**Acceptance Criteria:**

**Gitt** en innlogget student
**Når** Mine data åpnes
**Så** vises hver lagret CV og hver lagret analyse, og antallet som vises er lik antallet rader for kontoen i databasen (FR-22, UX-DR35)
**Og** Mine data ligger i toppfeltet og fanelinjen for innloggede (UX-DR5, UX-DR6)

**Gitt** sletting av en analyse, en lagret CV eller kontoen
**Når** studenten velger det
**Så** åpnes en bekreftelsesdialog med teksten fra EXPERIENCE, fokus på «Avbryt», og Esc lukker som «Avbryt» (FR-23, UX-DR35)
**Og** sletting kan ikke angres

**Gitt** at en lagret CV slettes
**Når** slettingen bekreftes
**Så** slettes også analysene som bruker den, i samme transaksjon (AD-12, AD-19)

**Gitt** at kontoen slettes
**Når** slettingen bekreftes
**Så** finnes ingen rader knyttet til kontoen i databasen etterpå, cookien slettes, og et gammelt token gir `IKKE_INNLOGGET` (FR-23, SM-6, AD-13)

### Story 4.7: Tilgangskontroll og sikkerhetstester

Som student,
vil jeg være sikker på at ingen andre kan se det jeg har lagret,
slik at jeg trygt kan bruke kontoen.

**Acceptance Criteria:**

**Gitt** to kontoer
**Når** konto A ber om en analyse eller CV som tilhører konto B, også med kjent id
**Så** gis `IKKE_FUNNET`, og skjermen viser «Fant ikke dette.» uten å avsløre om den finnes (FR-24, SM-7, AD-12)
**Og** automatiske tester dekker henting, endring og sletting på tvers av kontoer (SM-7)

**Gitt** lagringsadapteren
**Når** testene kjøres
**Så** tar hver funksjon `konto_id` som påkrevd argument, og ingen funksjon henter på id alene (AD-12)

**Gitt** en lagret CV og analyse
**Når** sikkerhetstestene kjøres
**Så** viser de at innholdsfeltene ikke kan leses direkte i databasen, at passordfeltet er en hash, at ingen setning fra en analysert CV står i loggutskriften, og at Mine data stemmer med radene i databasen (SM-9, NFR-6, NFR-7, FR-22)

### Story 4.8: Demokonto med historikk

Som sensor,
vil jeg logge inn på en ferdig utfylt demokonto,
slik at jeg kan se historikk og tilbakevendende gap uten å registrere meg.

**Acceptance Criteria:**

**Gitt** demomodus
**Når** appen starter
**Så** slettes og lages `demo.db` på nytt, og `services/historikk.seed_demokonto()` lager `demo@seksti-sju.local` / `demo1234` med én lagret analyse per testpar gjennom samme vei som `POST /api/analyser` (FR-27, AD-14)
**Og** seedingen gir minst ett tilbakevendende gap, og en test sjekker det (FR-21, FR-27)

**Gitt** normal modus
**Når** appen starter
**Så** finnes ingen demokonto (FR-27)

**Gitt** README
**Når** sensor leser den
**Så** står innloggingen til demokontoen der, og at registrering også er mulig i demomodus, men at kontoene forsvinner ved omstart (FR-27, AD-14)
