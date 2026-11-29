---
title: 'Avstemmingsreview: ARCHITECTURE-SPINE mot PRD, UX og technology.md'
reviewed: ARCHITECTURE-SPINE.md (draft 2026-11-29)
inputs:
  - ../../../prds/prd-Seksti-sju-2026-11-02/prd.md (final 2026-11-25)
  - ../../../ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md
  - ../../../ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md
  - ../../technology.md
  - ../.memlog.md
date: 2026-11-29
lens: reconcile (krav og stille begrensninger som spinen har droppet, motsier eller ikke gir et hjem)
---

# Avstemmingsreview — Seksti-sju arkitektur-spine

## Konklusjon

Spinen er solid på lagdeling, demomodus som adapterbytte, personvern og lagring, og `binds` dekker alle FR/NFR på papiret. Men den mangler en **API-kontrakt** (endepunkter og hvilke felter svarene må ha), og flere UX-oppførsler som krever data fra backend har derfor ikke noe hjem. Hvis ingen bestemmer dette, kommer frontend-stories til å regne selv, noe AD-4 forbyr. I tillegg er det tre stille kjøretidsfeller som kan velte SM-3 eller trinn 2 hos sensor: proxy-tidsavbruddet i Next.js, linjeskift i hashene og plassholdere i `.env.example`. Spinen bør få en kort seksjon «API-kontrakt» og noen presiseringer i eksisterende AD-er før epics og stories lages.

Alvorlighetsgrad: **critical** = bryter et primært suksesskriterium eller gjør en flyt umulig; **high** = stories vil gli fra hverandre eller bryte en AD; **medium** = uavklart regel som en story må finne opp; **low** = presisering.

---

## Funn

### R-1 (high) — Next.js-videresendingen kutter lange kall etter 30 sekunder

- **Kilde:** AD-2 (rewrites i `next.config.ts`), AD-6 (`timeout=30`, ett nytt forsøk i services), AD-11 (nytt forsøk ved feilet sitatkontroll), NFR-3, NFR-4, FR-15.
- **Problem:** Rewrites til en ekstern adresse i Next.js går gjennom en innebygd proxy med standard tidsavbrudd på 30 s (`experimental.proxyTimeout`). Et kall i trinn 2 kan bestå av flere språkmodellkall etter hverandre: et nytt forsøk ved feil form (NFR-2) og et nytt forsøk ved feilet sitatkontroll (FR-15), hvert med opptil 30 s tidsavbrudd. Det kan bli 60–120 s. Proxyen svarer da med 500 og en tom feilside før FastAPI er ferdig. Studenten får ikke feilkontrakten (AD-15), og «Prøv igjen» fra Voice and Tone vises aldri. Det samme kan skje i trinn 1 når et nytt forsøk følger etter et tregt svar.
- **Forslag:** Legg til i AD-2: «`next.config.ts` setter `experimental.proxyTimeout` høyere enn den lengste mulige kjeden i services (for eksempel 150 000 ms).» Legg til i AD-6/AD-11: et øvre tak på antall kall per brukerhandling (se R-8), slik at tallet kan regnes ut.

### R-2 (high) — Hashene tåler ikke ulike linjeskift og tegnnormalisering (SM-3-risiko)

- **Kilde:** AD-7 (DemoKlient slår opp på SHA-256 av inndata), AD-9 (`annonse_hash`), AD-10 (grense per SHA-256), FR-26 («samme resultat hver gang»), SM-3, NFR-9.
- **Problem:** Spinen hasher rå tekst. Ferdiginnspilte svar lages på én maskin. Sensor kloner repoet på Windows, der Git ofte sjekker ut `.docs/testdata/` med CRLF (`core.autocrlf=true`), mens `textarea.value` i nettleseren alltid gir LF. Med æøå kan også NFC og NFD variere. Da treffer ingen hash, demomodus svarer «bare testparene» for alle testpar, og SM-3 feiler hos sensor, men ikke hos gruppen. Spinen sier ikke hvilken tekst som hashes: den fra fila eller den fra nettleseren.
- **Forslag:** Ny regel i AD-7: «All hashing går gjennom én funksjon `core/fingeravtrykk.py` som normaliserer (CRLF→LF, Unicode NFC, trim av mellomrom på slutten av hver linje og hele teksten) før SHA-256. Den brukes av DemoKlient, `annonse_hash` og grensene.» Legg til `.gitattributes` med `.docs/testdata/** text eol=lf` i kildetreet, og en test som hasher testparene lest fra disk og sammenligner med fingeravtrykkene i `ferdiginnspilt/`.

### R-3 (high) — `.env.example`-flyten kan velte demomodus hos sensor

- **Kilde:** AD-14 («I demomodus lages midlertidige nøkler når de **mangler**»), FR-28 og UJ-5 (sensor kopierer `.env.example` til `.env`), SM-3, technology.md §2 (appen nekter å starte med tom **eller standard** `JWT_SECRET`).
- **Problem:** Hvis `.env.example` inneholder plassholdere som `ENCRYPTION_KEY=bytt-meg`, mangler ikke nøkkelen etter kopieringen. Den er bare ugyldig, og `Fernet("bytt-meg")` krasjer ved oppstart. I normal modus vil en plassholder for `JWT_SECRET` bli godtatt. Spinen sier heller ikke hva `DEMO_MODE` står til i `.env.example`.
- **Forslag:** Legg til i AD-14: «`.env.example` har `DEMO_MODE=true` og tomme verdier for alle hemmeligheter. `config.py` behandler tom verdi som manglende. I normal modus avvises også en `ENCRYPTION_KEY` som ikke er en gyldig Fernet-nøkkel, og en `JWT_SECRET` kortere enn 32 tegn.»

### R-4 (high) — «Lagre» (FR-19) er udefinert når API-et er tilstandsløst

- **Kilde:** FR-19 («sammen med teksten fra trinn 2 som hører til»), FR-20, FR-23, EXPERIENCE (Lagre på både Resultat og Forbedre, navnedialog, «Lagre» som utlogget fører til innlogging og tilbake), AD-9, AD-11, AD-12, datamodellen.
- **Problem:** Serveren har ingenting fra økten, så klienten må sende alt ved lagring. Spinen avgjør ikke:
  1. Om serveren **godtar klientens resultat** (score og klassifisering), eller **regner det ut på nytt** fra CV, stillingsannonse og nøkkelord. Godtar den klientens resultat, kan historikken få tall som aldri er regnet av kjernen, og tekst fra trinn 2 kan lagres uten å ha gått gjennom sitatkontrollen (AD-11).
  2. Hva som skjer med **Lagre på Resultat og så Lagre på Forbedre**, eller med lagring etter flere genereringer (opptil 3, i begge skrivemodusene). Blir det én rad som oppdateres, eller flere rader? Hvilke genereringer lagres?
  3. **Når en LAGRET_CV oppstår.** Lages den automatisk ved Lagre? Hva hvis samme CV lagres to ganger? Innhold kan ikke dedupliseres med en spørring, fordi alt er kryptert og AD-12 bare tillater id-er ukryptert.
  4. Hva **sletting av en lagret CV** (FR-23) gjør med analysene som peker på den: kaskade, `NULL`, eller en kopi av CV-en i analysen? Har ANALYSE egen kopi av CV-teksten, er CV-en ikke slettet når studenten sletter den.
  5. At innlogging og registrering fra «Lagre» **ikke kan laste siden på nytt** (full navigering eller `window.location`). Da tømmes `AnalyseKontekst` og analysen er borte, mens EXPERIENCE lover «tilbake til analysen».
- **Forslag:** Ny AD «Lagring av analyse»:
  - `POST /api/analyser` tar `cv`, `stillingsannonse`, `nokkelord`, `navn`, valgfri `lagret_cv_id` og valgfri trinn 2-tekst. `services/historikk` regner klassifisering og score ut på nytt i kjernen og kjører sitatkontrollen på trinn 2-teksten igjen før lagring.
  - Svaret gir `analyse_id`, som `AnalyseKontekst` holder på. Neste Lagre i samme økt bruker `PUT /api/analyser/{id}` og erstatter trinn 2-teksten med den siste genereringen (eller legger til, men det må velges).
  - En LAGRET_CV lages bare når analysen ikke kom fra en `lagret_cv_id` med uendret tekst.
  - Sletting av en LAGRET_CV sletter analysene som bygger på den (si det i bekreftelsesdialogen), eller ANALYSE har ingen egen CV-kopi.
  - Innlogging og registrering bruker `fetch` og navigering på klientsiden. Ingen full omlasting av siden.

### R-5 (high) — Svarkontrakten for trinn 1 mangler felter UX-en krever, og frontend vil da regne Treff-regelen selv

- **Kilde:** AD-4 (frontend regner aldri), FR-7 («treffordet uthevs i sitatet»), FR-10 med EXPERIENCE «Suksess: ny score» («58 → 65, ↑ 7 poeng … og hvilket nøkkelord som endret status»), EXPERIENCE «Samme nøkkelord som sist»/«nye nøkkelord hentes», gapanalysekortet («Ikke funnet-nøkkelord med annonseutdrag»), resultatoverskriften og navnedialogen («forhåndsutfylt med stillingstittel»), FR-4 (færre enn 10 med beskjed).
- **Problem:** Spinen nevner bare `annonse_hash` og «forrige og ny score» (AD-4). Disse feltene mangler, og uten dem må frontend finne dem på selv:
  - **Utheving (span) i sitatet.** For å utheve «prosjektet» for nøkkelordet «prosjekt», eller «matematikk» i «matematikkdidaktikk», må frontend bruke Treff-regelen. Da finnes den på to steder, noe AD-4 og AD-5 skal hindre. Det samme gjelder uthevet treff i forslagskortene og markerte setninger i FR-14.
  - **Forrige score og endret status.** API-et er tilstandsløst (AD-9) og vet ikke forrige score. Spinen sier at API-et returnerer begge, men ikke hvor serveren får den forrige fra. «Hvilket nøkkelord som endret status» er en sammenligning mellom to klassifiseringer, altså forretningslogikk.
  - **Om nøkkelordene ble gjenbrukt** (`nokkelord_gjenbrukt`). UX-en viser ulik tekst for de to tilfellene.
  - **Annonseutdrag per gap.** Nøkkelord står i grunnform og finnes ikke alltid ordrett i annonsen, så noen må avgjøre hvor utdraget kommer fra: språkmodellen (og da må det kontrolleres mot annonsen) eller kjernen.
  - **Stillingstittel.** Den brukes i resultatoverskriften og navnedialogen. Kommer den fra språkmodellen, må den inn i utdataene fra `hent_nokkelord`, i de ferdiginnspilte svarene og i `PROMPT_VERSJON`.
  - **Merknader i et vellykket svar.** Feilkontrakten (AD-15) dekker bare feil. «Annonsen har få konkrete krav» (FR-4) og «Samme nøkkelord som sist» trenger en kodet kanal i suksessvaret, fordi backend ikke sender tekst.
- **Forslag:** Legg til en seksjon «API-kontrakt» i spinen, med minst disse feltene i analysesvaret: `sprak`, `stillingstittel`, `nokkelord[] {tekst, klassifisering, sitat, uthev: [start, slutt], synonym, annonse_utdrag}`, `score`, `fordeling`, `annonse_hash`, `nokkelord_gjenbrukt`, `merknader: [kode]`, og ved ny analyse `forrige: {score, endret: [{nokkelord, fra, til}]}`. Til forrige score: la klienten sende med `forrige_cv` ved ny analyse. Da klassifiserer kjernen begge CV-ene mot de samme nøkkelordene og regner ut forskjellen deterministisk, uten å stole på tall fra klienten. Legg til i AD-4: «Frontend søker aldri i tekst for å utheve eller markere; alle spenn kommer fra API-et.»

### R-6 (medium) — Synonymlisten og testsettet har ikke noe hjem, og kjernen får ikke lese filer

- **Kilde:** §3/FR-5 (synonymliste «lagret i repoet»), §7 (fasitsammenligning med synonymlisten), AD-3 (`core/` bruker aldri filsystemet), AD-8 (testsettet leses av appen fra `.docs/testdata/`), AD-14 (seeding fra testsettet), kildetreet (ingen adapter for testdata).
- **Problem:** Delvis treff (FR-5) trenger synonymlisten, men spinen nevner den ikke. Den kan ikke leses i `core/` (AD-3), og ingen adapter eller service eier den. Det er heller ingen adapter som leser testparene, til demoskjermen eller til seeding, eller som finner stien til `.docs/testdata/` fra `backend/`.
- **Forslag:** Bestem enten (a) at synonymlisten er en Python-modul `core/synonymer.py` med data som konstant (enklest, og lett å teste), eller (b) at den er en fil som leses av `adapters/testdata.py` eller `config.py` og sendes inn i kjernen. Legg `adapters/testdata.py` (testpar, fasit og stiløsning ut fra `config.py`) inn i kildetreet.

### R-7 (medium) — Demomodus mangler endepunkt for testparvalg, og trinn 2-låsen er ikke kjent på forhånd

- **Kilde:** EXPERIENCE IA (Demo-skjermen «erstatter inndata-delen», fem kort med fagfelt, annonsetittel og språk), State Patterns (Forbedre låst for endret CV med lenken «Bruk opprinnelig CV»), FR-26, AD-7 (bare et `demomodus`-flagg).
- **Problem:** Det finnes ingen rute som lister testparene eller gir CV- og annonsetekst for et testpar. Frontend kan ikke lese `.docs/testdata/`. UX-en viser Forbedre som låst *før* studenten trykker, men etter AD-7 vet man det først når kallet feiler. Og feilkoden er den samme som for «egen tekst», enda UX-en har ulik tekst for de to tilfellene. Fingeravtrykket for trinn 2 (stillingsannonse + CV) mangler også **skrivemodus/oppgave**. Foreslå og Skriv om har ulike ferdiginnspilte svar og kan ikke dele nøkkel.
- **Forslag:** Legg inn `GET /api/oppsett` → `{demomodus}` og `GET /api/demo/testpar` (bare i demomodus; id, fagfelt, tittel, sprak, cv, stillingsannonse, aldri fasit). Analysesvaret i demomodus får `trinn2_tilgjengelig: bool`, regnet ut i DemoKlient og services ved å slå opp fingeravtrykket. Egen feilkode `TRINN2_BARE_UENDRET_CV`. Fingeravtrykket i AD-7 blir `hash(stillingsannonse, cv, skrivemodus, PROMPT_VERSJON)`.

### R-8 (medium) — Grensene og nye forsøk teller ulike ting, og UX-teksten virker ikke med hash-nøkkelen

- **Kilde:** NFR-12 (3 genereringer «per analyse», 20 kall per time), AD-10 (3 per hash av stillingsannonse + CV), EXPERIENCE («Du har laget 3 utkast til denne analysen. **Start en ny analyse** for å lage flere.»), NFR-2/FR-15 (nye forsøk), §6.3 («noen få kall per generering»), AD-6 (`generer(oppgave, …)`).
- **Problem:**
  - En ny analyse med samme CV og stillingsannonse gir samme hash, så grensen står fast til omstart. UX-teksten lover noe arkitekturen ikke holder.
  - Det er ikke bestemt om et nytt forsøk (NFR-2, FR-15) og en generering som feilet teller mot 3 og mot 20.
  - Det er ikke bestemt hvor mange `generer`-kall én generering er. Foreslå trenger både forbedringsforslag og brevdisposisjon, og Skriv om både omskrevet tekst og søknadsbrevutkast.
  - Bak Next.js-proxyen er IP-en alltid `127.0.0.1`. Timegrensen blir da i praksis felles for hele maskinen. Det betyr noe for brukertesten (SM-4: tre personer etter hverandre i normal modus, innen en time).
- **Forslag:** Presiser AD-10: én brukerhandling «Lag forslag» = én generering. Den teller 1 mot grensen på 3 bare hvis den lyktes. Hvert kall til porten, også nye forsøk, teller 1 mot 20. Én generering = ett `generer`-kall som returnerer begge delene for skrivemodusen i én strukturert modell. Til nøkkelen for 3-grensen: endre UX-teksten til «Endre CV-en for å lage flere», eller nøkle på et `analyse_id` som serveren lager per analysesvar. Skriv i spinen at IP-grensen i praksis er felles lokalt, og at det er godtatt.

### R-9 (medium) — Spørsmålene og markeringene i trinn 2 har ikke noe hjem i kjernen, og de krasjer med Pydantic-regelen

- **Kilde:** FR-12 og FR-13 (Ikke funnet gir et spørsmål, «uten ferdig tekst»), FR-14 (setning som nevner et Ikke funnet-nøkkelord **markeres**, forkastes ikke), §6.1 (markeringen håndheves i kode), AD-11 («minst ett sitat per forbedringsforslag»; omskrevet tekst med et Ikke funnet-nøkkelord forkastes), NFR-8.
- **Problem:**
  - Et spørsmål om et nøkkelord som er Ikke funnet har ikke noe sted i CV-en å peke på. Pydantic-kravet om minst ett sitat per forbedringsforslag tvinger da språkmodellen til å finne på et sitat, eller gjør at spørsmålet forkastes.
  - AD-11 sier ingenting om markering i søknadsbrevutkastet: hvilken setningsdeling som brukes, at Treff-regelen gjelder, og at markeringen er spenn i svaret.
  - Det er ikke bestemt hvem som lager spørsmålet: språkmodellen, kjernen med en mal, eller frontend fra `meldinger.ts`. Det avgjør språket (NFR-8: spørsmål ved engelsk CV) og om det kan bli dikting.
- **Forslag:** Utvid AD-11:
  - Spørsmål lages deterministisk i kjernen, ett per Ikke funnet-nøkkelord (innenfor taket på 8), som `{type: "sporsmal", nokkelord}` uten sitat. Frontend viser teksten fra `meldinger.ts` på CV-språket.
  - Sitatkravet gjelder bare forslag av typen `rad`.
  - `core/sitatkontroll.py` markerer setninger i søknadsbrevutkastet med Treff-regelen og returnerer `markeringer: [{start, slutt, nokkelord}]`.

### R-10 (medium) — Språkkontrollen med lingua har uavklarte valg som FR-3 avhenger av

- **Kilde:** AD-5 (`lingua-language-detector`), FR-3 (tysk gir «støttes ikke», norsk med engelske fagord gir norsk), Ordliste («norsk»), NFR-4 (2 s i demomodus).
- **Problem:**
  - Bygges detektoren bare med bokmål og engelsk, blir tysk tekst klassifisert som ett av dem, og «støttes ikke» kan aldri oppstå.
  - lingua skiller bokmål og nynorsk. Det er ikke bestemt om nynorsk teller som `nb`.
  - Å bygge detektoren tar tid og minne. Bygges den per kall, ryker 2 s-kravet i demomodus.
  - lingua leser modellfiler fra pakken. Det er I/O i `core/`, i strid med ordlyden i AD-3.
- **Forslag:** Presiser AD-5:
  - Detektoren bygges én gang ved oppstart, med et fast sett av vanlige europeiske språk, eller alle språk i low-accuracy-modus.
  - Bokmål og nynorsk gir `nb`. Andre språk gir `SPRAK_STOTTES_IKKE`.
  - Legg til et unntak i AD-3 for lingua sin innebygde modellinnlasting.

### R-11 (medium) — Valideringsfeil i FastAPI sender CV-en tilbake og bryter feilkontrakten

- **Kilde:** AD-15 (all feil i formen `{feil:{kode,detaljer}}`), AD-17 og NFR-7, FR-1 (over 15 000 tegn), FR-2 (over 5 MB, feil filtype).
- **Problem:** FastAPIs standardsvar for 422 (`RequestValidationError`) inneholder `input`, altså den innsendte teksten. Lengdegrenser i Pydantic gir dermed et svar som bryter AD-15 og sender CV-en eller stillingsannonsen tilbake, slik at den kan havne i nettleserens logg. `str(ValidationError)` inneholder også `input_value` og kan havne i serverloggen ved et unntak.
- **Forslag:** Legg til i AD-15: «`main.py` registrerer en egen handler for `RequestValidationError` og `HTTPException` som oversetter til feilkoder (`ANNONSE_FOR_LANG`, `TOMT_FELT`, `FEIL_FILTYPE`, …) uten innsendte verdier. Loggen skriver aldri `str(exc)` for valideringsfeil.» Utvid testen i AD-17 til også å sende en for lang annonse.

### R-12 (medium) — PDF-utlesing er et eget steg før analysen, men har verken rute eller avhengighet

- **Kilde:** FR-2 og EXPERIENCE («Etter opplasting vises utlest tekst i tekstområdet **før** «Analyser»»), kartet over evner (FR-1, FR-2 → `services/analyse`).
- **Problem:** Kartet knytter PDF-utlesing til analysen, men UX-en krever et eget, tilstandsløst kall som bare returnerer tekst. Opplasting av filer i FastAPI krever pakken `python-multipart`, som ikke står i Stack. Regelen for «ingen lesbar tekst» er heller ikke beskrevet (tom tekst etter trim, eller under N tegn).
- **Forslag:** Legg inn `POST /api/pdf/tekst` (multipart, maks 5 MB sjekket i API-laget, svar `{tekst}` eller `PDF_UTEN_TEKST`/`FEIL_FILTYPE`), en egen `services/pdf` eller en funksjon i `services/analyse`, og `python-multipart` i Stack.

### R-13 (low) — Tilbakevendende gap og fasit trenger en symmetrisk sammenligning, ikke Treff-regelen direkte

- **Kilde:** FR-21 («samme regel som Treff»), §7 (fasit: Treff **og** Delvis treff med synonymlisten), AD-5 (klassifiseringen er eneste sammenligningsregel).
- **Problem:** Treff-regelen sammenligner et nøkkelord med en tekst og tillater sammensatte ord. Brukt mellom to nøkkelord blir «matematikk» og «matematikkdidaktikk» samme gap, og resultatet avhenger av hvilket nøkkelord som står først. §7 bruker i tillegg synonymer, mens FR-21 ikke gjør det.
- **Forslag:** Legg til i AD-5 én funksjon i kjernen, `samme_nokkelord(a, b, sprak, med_synonymer)`: normalisert grunnform + bøyningsendelser, uten regelen for sammensatte ord, og symmetrisk. FR-21 bruker `med_synonymer=False`, §7 `True`. Lagret analyse må ha `sprak`, slik at bare gap på samme språk sammenlignes.

### R-14 (low) — Seedingen av demokontoen må gi minst ett tilbakevendende gap

- **Kilde:** FR-27, UJ-5 (klimaks: «ferdig utfylt historikk»), FR-21 (minst to analyser), AD-14.
- **Problem:** Fem testpar fra fem fagfelt deler kanskje ingen gap. Da viser demohistorikken den tomme tilstanden for tilbakevendende gap, og FR-21 kan ikke vises i demoen. Spinen sier heller ikke om seedingen kjører den ekte kjeden (services + DemoKlient) eller bruker statiske data.
- **Forslag:** Seedingen kjører `services/analyse` med DemoKlient, slik at tallene alltid stemmer med kjernen. Den lager minst to analyser med samme CV mot to stillingsannonser på samme språk med et felles gap. Lag en test for dette.

### R-15 (low) — Mindre presiseringer

- **API-kall bare fra klientkomponenter.** AD-2 krever relative stier, og de virker ikke i `fetch` fra serverkomponenter i App Router. Skriv det, så ingen story innfører `API_INTERNAL_URL` eller henting på serversiden (technology.md §6.9 har den mekanismen).
- **Samtykke (FR-17) håndheves på serveren.** Registreringen avvises uten `samtykke: true`. Vurder å lagre tidspunktet for samtykket, ukryptert som et tidsstempel etter AD-12.
- **Token etter sletting av konto.** En gyldig JWT kan peke på en slettet `konto_id`. Avhengigheten i AD-13 må gi 401 når kontoen ikke finnes. Utlogging sletter cookien. Levetiden til tokenet er ikke satt.
- **SQLite og fremmednøkler.** `ON DELETE CASCADE` virker ikke uten `PRAGMA foreign_keys=ON` per tilkobling. Enten slår adapteren det på, eller kontosletting sletter eksplisitt per tabell (AD-12 antyder det siste; skriv det).
- **Språk i historikken.** For at `lang="en"` (konvensjonene, EXPERIENCE) skal virke også i Historikk og Mine data, må `sprak` lagres på ANALYSE og LAGRET_CV og være med i alle svar med innhold.
- **Grense på innlogging.** technology.md har grense per IP på innloggingsruter. Spinen har det bare for språkmodellen. For en lokal app er det greit, men det bør stå i Deferred, slik at det er et bevisst valg.
- **Fremdriftskortet.** Trinnene «Leser CV-en», «Henter nøkkelord», «Regner ut score» kan ikke følge de faktiske trinnene i backend med ett synkront kall. Deferred sier «uten strømming». Skriv at trinnene er tidsstyrt i frontend og ikke er et API-krav, så ingen story lager et endepunkt for status.
- **Rekkefølgen i `services/analyse`.** UJ-2 krever at språkkontrollen stopper før noe sendes. Skriv rekkefølgen: validering → språk → grense → nøkkelord (gjenbruk eller port) → klassifisering → score.
- **FR-11-teksten nevner modellnavnet.** `meldinger.ts` sier «Claude Haiku 5.5 fra Anthropic». Endres modellen i `config.py`, blir teksten feil. Enten kommer modellnavnet fra `GET /api/oppsett`, eller endring av modell krever at `meldinger.ts` oppdateres. Skriv det inn i AD-6.

---

## Sjekket og funnet i orden

- NFR-11 (CV-en ut i trinn 1): `hent_nokkelord(annonse)` tar bare annonsen, kjernen gjør ingen I/O, og bare adapteren importerer `anthropic`. God dekning.
- FR-25 og FR-26 (ingen kall i demomodus): dekket av adapterbyttet og at `ANTHROPIC_API_KEY` ikke kreves.
- FR-10 og §6.2 (ingenting på serveren): dekket av AD-9, med unntak av hvordan forrige score skaffes (R-5).
- FR-11 (informasjon før første generering i en økt): kan løses bare i frontend med et flagg i `AnalyseKontekst`. Ingen backend trengs, bortsett fra modellnavnet (R-15).
- FR-22, FR-23, FR-24, SM-6, SM-7, NFR-6: dekket av AD-12 og AD-13, med presiseringene i R-4 og R-15.
- Avvikene fra technology.md (Postgres, Docker, Caddy, Redis, Alembic, shadcn, TanStack Query, mock-fallback i normal modus) er valgt bevisst og begrunnet i .memlog og Deferred. Ingen konflikt, bortsett fra plassholderregelen (R-3) og grensen på innlogging (R-15).

## Anbefalt rekkefølge

1. R-1, R-2 og R-3 (små presiseringer i AD-2, AD-7 og AD-14; beskytter SM-3 og trinn 2).
2. Ny seksjon «API-kontrakt» som løser R-5, R-7 og R-12, og en ny AD for lagring (R-4).
3. Presiser AD-10 og AD-11 (R-8, R-9) før stories for trinn 2.
4. Resten kan tas i samme oppdatering eller som akseptkriterier i stories.
