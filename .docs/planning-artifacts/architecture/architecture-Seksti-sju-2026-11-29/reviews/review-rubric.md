---
title: Rubrikkgjennomgang av ARCHITECTURE-SPINE.md (Seksti-sju)
reviewed: .docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md (status draft, 2026-11-29)
date: 2026-11-29
lens: god-spine-sjekkliste + kursrubrikk («teknologivalg begrunnet og ikke mer komplekst enn appen trenger»)
---

# Rubrikkgjennomgang — arkitektur-spine Seksti-sju

## Konklusjon

Spinen er god og nesten klar til bruk. Den låser de store skillelinjene (stack, lagdeling, demomodus som adapterbytte, ingen dikting i kjernen, lagring med `konto_id`, feilkontrakt, genererte typer, logger). Kartet dekker alle FR-ene, og kjøremiljøet er beskrevet. Men noen få steder kan to stories fortsatt bygge hver sin løsning, og to av dem kan ødelegge SM-3 (sensor kjører demomodus) uten at noen merker det før README-testen:

1. Fingeravtrykket (SHA-256) er ikke definert: hverken normalisering av teksten eller hva som inngår (skrivemodus mangler).
2. Testsettet og synonymlisten er Markdown-filer som noen må lese og tolke, men ingen enhet eier det, og `core/` har ikke lov til å lese filer.

Alt annet er middels eller lavt og kan rettes med en setning eller to hver.

## Sjekkliste

| Punkt | Vurdering | Kommentar |
| --- | --- | --- |
| Låser de reelle skillelinjene, mangler ingen | **Delvis** | Mangler: tekstnormalisering og fingeravtrykk (F1), eier av testsett og synonymliste (F2), hva én «generering» er i trinn 2 (F3), Lagre-flyten og når en CV blir `LAGRET_CV` (F5), hvem som markerer setninger i FR-14 (F6), hvordan services kobles inn i rutene (F8). |
| Hver regel kan håndheves og hindrer det den skal | **Stort sett** | AD-3 sier at pilene er eneste lovlige retning, men `api/` må bruke `core/feilkoder.py` og diagrammet har ingen pil API→CORE (F7). AD-7 («resten av koden vet ikke modusen») kolliderer med AD-10 («gjelder ikke i demomodus») (F7). AD-3 og AD-9 håndheves i dag bare av lesing; en enkel test hjelper (F12). |
| Ingenting under Deferred lar enheter spre seg | **Nesten** | «Skjerpet sitatkontroll per setning» er et åpent spørsmål, ikke noe som er utsatt, og det avgjør formen på Pydantic-modellene i trinn 2 (F9). Resten av listen er trygg. |
| Teknologien er gjeldende | **Ett tydelig varsel** | TypeScript 7.0.2 (den nye Go-kompilatoren) sammen med `openapi-typescript` 7 (bruker TS-kompilator-API-et for å skrive ut typer) og Next.js typesjekk: må verifiseres (F10). `python-multipart` (trengs for PDF-opplasting i FastAPI) og `httpx` (trengs for `TestClient`) står ikke i Stack-tabellen. bcrypt 5 gir feil på passord over 72 byte. |
| Dekker PRD-ens funksjoner | **Ja** | Alle FR-1 til FR-28 og NFR-1 til NFR-12 er bundet og står i kartet. Små hull: FR-14-markering (F6), at FR-12 bruker spørsmål ved Ikke funnet håndheves ikke i kode, grensen på 10–15 nøkkelord og formen på nøkkelordene (FR-4) er ikke plassert. |
| Alle dimensjoner er avgjort, utsatt eller åpne | **Delvis** | Miljøer, leverandør, logger og kjørevei er gode. Mangler: `*.db` i `.gitignore`, `.gitattributes`, proxy-timeout, verktøy for å spille inn svar, hva Node-kravet til sensor er, og ingen egen seksjon for åpne spørsmål (F4, F11, F13). |
| Ikke mer kompleks enn nødvendig | **Ja, med én merknad** | Heksagonal lagdeling er begrunnet med demomodus og NFR-11. Stacken følger `technology.md`. JWT, Fernet og genererte typer er moderate valg. Men Stack-tabellen begrunner ingen valg; kursrubrikken spør etter nettopp det (F14). |
| Mermaid-syntaks | **Gyldig** | Alle tre diagrammene er sjekket manuelt: `flowchart LR` med `-->|tekst|` og `-.tekst.->`, `[( )]` for sylinder og `erDiagram` med kardinaliteter og etikett i anførselstegn. Ingen ugyldige tegn i starten av nodetekst. Diagram 1 gir et innholdsfeil (F7), men ingen syntaksfeil. |

## Funn

Alvorlighet: **Høy** = kan stoppe et primært suksesskriterium eller gi to løsninger som ikke passer sammen. **Middels** = sannsynlig avvik mellom stories. **Lav** = opprydding.

### F1 — Fingeravtrykk og tekstnormalisering er ikke definert (Høy)

AD-7 (DemoKlient), AD-9 (`annonse_hash`) og AD-10 (grenser) bruker hver sin «SHA-256 av …», men spinen sier ikke hvordan teksten normaliseres før hashing. Ingen funksjon eier dette heller. Dette er en reell feil, ikke en teoretisk:

- `.docs/testdata/01-okonomi/cv.md` har **CRLF**-linjeskift i dette arbeidstreet (`core.autocrlf=true`, ingen `.gitattributes`). En sensor på Mac/Linux får LF. Nettleserens `textarea.value` gir LF. Ferdiginnspilte svar nøklet på hash av én variant blir ikke funnet med den andre, og da gir demomodus feilkoden «bare testparene» (FR-26). **SM-3 feiler.**
- AD-7 sier at trinn 2 slås opp på «stillingsannonse + CV». Foreslå og Skriv om gir da **samme nøkkel**, så demo kan bare spille av én av skrivemodusene (FR-26 krever begge).

**Fiks:** Legg til i AD-7 (eller som ny AD): «`core/fingeravtrykk.py` er eneste sted tekst hashes: CRLF→LF, trim, slå sammen mellomrom, så SHA-256 av UTF-8. Trinn 1-nøkkel = `PROMPT_VERSJON` + annonse; trinn 2-nøkkel = `PROMPT_VERSJON` + oppgave/skrivemodus + annonse + CV.» Legg til `.gitattributes` med `.docs/testdata/** text eol=lf` i kildetreet. AD-9 og AD-10 bruker samme funksjon.

### F2 — Ingen eier av testsettet og synonymlisten (Høy)

Testparene ligger som `cv.md`, `stillingsannonse.md`, `fasit.md` (Markdown-tabeller) og `synonymliste.md` (Markdown-tabeller per språk). `core/klassifisering.py` trenger synonymlisten, men AD-3 forbyr `core/` å lese filer, og kildetreet har ingen adapter for testdata. Dermed blir disse spørsmålene stående åpne, og ulike stories kan svare ulikt:

- Hvem tolker `synonymliste.md`, og blir den sendt inn i kjernen som argument?
- Blir Markdown-syntaksen (`#`, `**`, `-`) i `cv.md` sendt som CV-tekst? Det påvirker sitater (FR-7), språktesten og hashen.
- Hvem tolker `fasit.md` for SM-1-testene og seedingen av demokontoen?
- Hvilket endepunkt viser testparlisten på Demo-skjermen (fagfelt, tittel, språk)?

**Fiks:** Legg `adapters/testsett.py` (eller `adapters/filer.py`) i kildetreet og AD-8: den eneste som leser `.docs/testdata/`, og den gir `Testpar`- og `Synonymliste`-objekter. Kjernen får synonymlisten som argument. Skriv i AD-8 om CV-teksten sendes ordrett som Markdown (anbefalt: ja, ordrett, så sitater stemmer). Nevn ruten for testparlisten.

### F3 — Hva «én generering» i trinn 2 er, er ikke avgjort (Middels)

`generer(oppgave, cv, annonse, nokkelord)` har ingen verdier for `oppgave`. Er Foreslå ett kall som gir forslag og brevdisposisjon, eller to kall? Det avgjør fingeravtrykket til DemoKlient (F1), tellingen i AD-10 («3 genereringer») og hvor mange Pydantic-modeller som finnes. PRD §6.3 sier «noen få kall per generering».

**Fiks:** I AD-6: «`oppgave` er `foresla` eller `skriv_om`; én generering = ett kall som gir én Pydantic-modell med både CV-delen og brevdelen. Det er denne AD-10 teller.» Eller avgjør at det er to kall, og skriv det.

### F4 — Next.js-proxyen kan kutte lange kall (Middels, må verifiseres)

Rewrites i Next.js går gjennom en innebygd proxy med egen timeout (`experimental.proxyTimeout`, standard rundt 30 s). Trinn 2 kan ta 30 s for kallet pluss ett nytt forsøk (NFR-2 / AD-11), altså opptil rundt 60 s. Da får nettleseren en 500 eller «socket hang up» i stedet for feilkontrakten (AD-15).

**Fiks:** I AD-2: «`next.config.ts` setter proxy-timeout høyere enn den samlede tiden backend kan bruke (for eksempel 90 s).» Eller skriv en samlet tidsramme per forespørsel i AD-6. Verifiser mot Next 16.4.

### F5 — Lagre-flyten og lagret CV er ikke avgjort (Middels)

API-et er tilstandsløst (AD-9), så ved «Lagre» (FR-19) må klienten sende alt. Spinen sier ikke om serveren lagrer resultatet klienten sender, eller regner ut klassifisering og score på nytt med `core/`. AD-4 tilsier det siste. Det står heller ikke når en CV blir `LAGRET_CV` (automatisk ved første lagring? egen knapp? dedup på hash?). Det er heller ikke avgjort hvilken tekst fra trinn 2 som lagres når det er flere genereringer, eller hvordan «Analyser lagret CV mot ny annonse» (FR-20) får CV-teksten.

**Fiks:** Én setning i AD-12 eller AD-9: «Lagre sender annonse, CV, nøkkelord, navn og siste tekst fra trinn 2. Serveren regner klassifisering og score på nytt i `core/` og lagrer CV-en som `LAGRET_CV` hvis fingeravtrykket ikke finnes fra før på kontoen. Gjenbruk av CV: frontend henter CV-teksten og legger den i `AnalyseKontekst`.»

### F6 — FR-14-markeringen og FR-12-spørsmålet har ingen eier (Middels)

AD-11 forkaster omskrevet tekst med Ikke funnet-nøkkelord. Men FR-14 krever at **setninger** i søknadsbrevutkastet som nevner et Ikke funnet-nøkkelord **markeres**, ikke forkastes. Det sier ingen AD hvem som gjør. Gjør frontenden det, bryter det AD-4, og det trengs en felles setningsdeling. Regelen om at forbedringsforslag for Ikke funnet skal være et spørsmål uten ferdig tekst (FR-12, FR-13) er heller ikke plassert i kode.

**Fiks:** Utvid AD-11: «`core/sitatkontroll.py` deler søknadsbrevutkastet i setninger og returnerer `markert: true` for setninger som treffer et Ikke funnet-nøkkelord (samme regel som i `klassifisering.py`). Forslag for Ikke funnet-nøkkelord har `type: sporsmal` og ingen omskrevet tekst; ellers forkastes de.»

### F7 — Diagrammet og to regler motsier hverandre (Middels)

- `api/` må bruke `core/feilkoder.py` (AD-15) og kanskje enumer for klassifisering, men diagram 1 har ingen pil `API --> CORE`, og teksten sier at pilene er den eneste lovlige retningen. Det gjør AD-3 umulig å følge bokstavelig.
- AD-7: «resten av koden vet ikke hvilken modus den kjører i». AD-10: «grensen … gjelder ikke i demomodus». `services/grenser.py` må dermed vite modusen.

**Fiks:** Legg til `API --> CORE` (bare `feilkoder` og enumer). Endre AD-10 til «oppsettet kobler inn en grense som slipper alt gjennom i demomodus», så modusen bare finnes i `config.py` og `main.py`.

### F8 — Hvordan services kobles inn i rutene er ikke avgjort (Middels)

AD-3 sier at services får adaptere fra oppsettet, men ikke hvordan rutene får tak i services. Uten en regel lager én story `app.state`, en annen globale variabler og en tredje `Depends`-fabrikker per rute.

**Fiks:** I AD-3: «`main.py` bygger alle services én gang og legger dem på `app.state`. Rutene får dem bare via funksjoner i `api/avhengigheter.py` (`Depends`), som også inneholder innloggingsavhengigheten fra AD-13.»

### F9 — Det åpne punktet om sitatkontroll står under Deferred (Middels)

«Skjerpet sitatkontroll per setning» er et åpent spørsmål mot PRD-en. Svaret avgjør formen på modellene i trinn 2 (sitat per avsnitt eller per setning), og den formen bruker både forbedre-storyen, DemoKlient-opptaket og frontenden. Spinen har ingen egen seksjon for åpne spørsmål.

**Fiks:** Lag en seksjon «Åpne spørsmål» med dette punktet, en standard som gjelder til det er avgjort («sitater per avsnitt, slik PRD-en sier nå»), en eier og en frist (før stories for trinn 2). Ta også med UX-ens åpne punkt om Demo-skjermen.

### F10 — Teknologi som må sjekkes (Middels)

- **TypeScript 7.0.2:** TS 7 er den nye kompilatoren skrevet i Go. `openapi-typescript` 7.x bruker TypeScript-kompilatorens JS-API til å skrive ut typer, og Next.js gjør typesjekk med `typescript`-pakken. Begge kan feile eller kreve TS 5.x/6.x. Verifiser, og lås ellers til siste 5.9/6.x. For nybegynnere er det tryggest å velge versjonen Next-malen bruker.
- **Mangler i Stack:** `python-multipart` (FastAPI krever den for `UploadFile`, altså FR-2) og `httpx` (for `TestClient`, nevnt i AD-3). Alternativet er `fastapi[standard]`.
- **bcrypt 5.0.0:** kaster feil på passord over 72 byte. Legg en maksimal lengde i skjemaet for registrering.
- **lingua:** Spinen sier ikke hvilke språk detektoren bygges med, eller om nynorsk (`NYNORSK`) regnes som `nb`. Bygges detektoren med alle språk, kan bokmål med fagord bli tolket som dansk og gi «språket støttes ikke». Den bruker også mye minne. **Fiks:** «Detektoren bygges med alle språk (for å kunne si «ikke støttet»); `BOKMAL` og `NYNORSK` gir `nb`; dansk/svensk med lav margin mot bokmål tolkes som `nb`», eller en annen eksplisitt regel testet mot kanttilfellene.

### F11 — Driftsdetaljer som mangler (Lav til middels)

- `.gitignore` har ikke `*.db`. `app.db` har e-post i klartekst, så legg `backend/*.db` (eller `DATABASE_PATH`-mappa) inn i AD-14 og `.gitignore`.
- Ingen verktøy for å spille inn svar. AD-8 sier at svarene spilles inn på nytt, men ikke med hva. Legg `backend/scripts/spill_inn.py` i kildetreet: kjører `AnthropicKlient` over testsettet og lagrer JSON med de samme Pydantic-modellene som DemoKlient leser, med fingeravtrykket fra F1 som filnavn.
- `DATABASE_PATH` står under konvensjoner, men AD-7 sier at oppsettet velger `demo.db` eller `app.db`. Avgjør om variabelen overstyrer valget.
- `create_all` oppdaterer ikke tabeller som endres. Skriv i README/AD-12 at `app.db` slettes når modellene endres i v1.
- Krav til Node for sensor: Next 16 trenger Node 20.9 eller nyere. README bør si «Node 20.9+ (testet på 26)» og bruke `engines` i `package.json`, så sensor ikke må installere den nyeste.
- Repoet ligger i OneDrive. SQLite-filer og `node_modules` i en synkronisert mappe kan gi låsefeil på gruppens egne maskiner. Det er bare en merknad.

### F12 — Regler som bør håndheves av tester (Lav)

- AD-3: en pytest som går gjennom `ast`-importene i `backend/app/core/` og feiler ved forbudte moduler. Samme sjekk for `anthropic` utenfor `adapters/sprakmodell/` (AD-6) og `sqlalchemy` utenfor `adapters/lagring/` (AD-12).
- AD-9: grep-test for at `localStorage` og `sessionStorage` bare brukes i temamodulen.
- AD-15: nevn at `RequestValidationError` og `HTTPException` får egne håndterere. FastAPIs standard 422-svar (`{"detail": …}`) bryter ellers kontrakten, og standardsvaret tar med inndata.
- AD-17: testen bør også dekke en feil (unntak fra Pydantic-validering av svaret fra språkmodellen), ikke bare en analyse som går bra.
- AD-13: sett utløpstid på JWT, og la avhengigheten sjekke at kontoen fortsatt finnes. Etter FR-23 (slettet konto) er tokenet ellers fortsatt gyldig.

### F13 — Testing og README (Lav)

Testmiljøet er beskrevet (pytest, ingen nett, `.docs/testdata/`). Disse mangler:

- Hvordan NFR-11 testes. Forslag: en spion-port som bekrefter at CV-teksten aldri gis til `hent_nokkelord`. Signaturen i AD-6 gjør det mulig.
- At SM-1- og SM-2-testene trenger ferdiginnspilte svar som finnes i repoet.
- At README skal ha innloggingen til demokontoen (FR-27).

### F14 — Kursrubrikken: valgene er ikke begrunnet i spinen (Lav, men viktig for vurderingen)

Stack-tabellen har bare navn og versjon. Begrunnelsene og de forkastede alternativene (Postgres+Docker, bare Python, SQLCipher, JWT i localStorage) står bare i `.memlog.md`. Faglærer skal vurdere om teknologivalgene er begrunnet og ikke mer komplekse enn nødvendig.

**Fiks:** Legg til en kolonne «Hvorfor» i Stack-tabellen med én linje per valg, for eksempel «SQLite: ingen installasjon for sensor (SM-3)». Ta også med en linje om hvorfor heksagonal lagdeling er nok og ikke for mye: den gjør demomodus til ett bytte og hindrer at CV-en forlater kjernen.

## Kompleksitet

Spinen er ikke mer kompleks enn nødvendig:

- **Fire lag i backend:** forsvarlig fordi demomodus, testing uten nøkkel og NFR-11 trenger et bytte på ett sted.
- **Genererte typer:** koster et ekstra steg (`npm run typer` krever at backend kjører), men hindrer at API og frontend glir fra hverandre.
- **JWT + Fernet + bcrypt:** følger `technology.md` og NFR-6.

Mulige forenklinger hvis tiden blir knapp (ikke krav):

- Sesjonstabell i SQLite i stedet for JWT, så sletting og utlogging blir enklere.
- Én `npm install` med npm workspaces i stedet for to.

## Det som er bra

- Demomodus som adapterbytte, med fingeravtrykk som automatisk gjør trinn 2 bare tilgjengelig for uendret CV. Det er en elegant måte å oppfylle FR-26 på (når F1 er rettet).
- AD-6 legger det nye forsøket i services og setter `max_retries=0`, så ventetiden blir forutsigbar.
- AD-12 krever `konto_id` i hver funksjon i lagringsadapteren, så tilgangskontrollen (FR-24) følger av formen og ikke av disiplin.
- Feilkontrakt med koder og norske tekster bare i frontend (AD-15).
- Tabellen over miljøer og kjøreveien gjør SM-3 og FR-28 etterprøvbare.
