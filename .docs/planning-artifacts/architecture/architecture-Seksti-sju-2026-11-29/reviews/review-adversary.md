---
title: 'Adversarial review — ARCHITECTURE-SPINE (Seksti-sju)'
reviewed: ARCHITECTURE-SPINE.md (draft, 2026-11-29)
reviewer: adversary (to uavhengige byggere, én sesjon hver)
created: '2026-11-29'
---

# Adversarial review av arkitektur-spinen

## Dom

Spinen låser stack, lagdeling, porter og personvern godt, men den låser nesten ingen **datakontrakter mellom enhetene**. To Claude Code-sesjoner som bygger hver sin story og følger hver AD bokstavelig, vil uenige om formen på analyseresultatet, hva klienten sender tilbake ved ny analyse, trinn 2 og «Lagre», hvordan hashene regnes, og hvilke feilkoder som finnes. Tre av hullene (tekstnormalisering før hash, uautentisert gjenbruk av nøkkelord, og «Lagre»-flyten) er kritiske: det første gjør at demomodus feiler på sensors Windows-maskin, det andre lar klienten omgå FR-26, og det tredje gir to eiere av lagret resultat.

**Metode.** For hvert hull konstrueres story A og story B som begge er i samsvar med alle AD-er, men som ikke virker sammen. Hvert hull får en foreslått ny eller strammet AD med eksakt regeltekst (norsk, klar til å limes inn). Nummereringen AD-18 og oppover er forslag.

**Funn fra repoet som skjerper hullene:**

- `.docs/testdata/*/cv.md` og `stillingsannonse.md` ligger på disk med **CRLF** (`core.autocrlf=true`, ingen `.gitattributes`). En `<textarea>` normaliserer linjeskift til LF. SHA-256 av fila og av det nettleseren sender er derfor ulike.
- Testparene er Markdown (`# Trainee økonomi og regnskap – Nordvik Handel AS`, `**…**`, `- …`). Stillingstittel, fagfelt og språk finnes bare som Markdown-tekst og i `fasit.md` («Språk: norsk»).
- `synonymliste.md` ligger i `.docs/testdata/` som Markdown-tabell, mens AD-3 forbyr kjernen å lese filer.

## Oppsummering

| # | Hull | Alvor | Foreslått tiltak |
|---|---|---|---|
| 1 | Tekstnormalisering og fingeravtrykk er udefinert | Kritisk | Ny AD-18 |
| 2 | Gjenbruk av nøkkelord er uautentisert (`annonse_hash` kan forfalskes) | Kritisk | Stram AD-9 |
| 3 | «Lagre»: klientens resultat eller serverens? Identitet for ANALYSE og LAGRET_CV | Kritisk | Ny AD-19 |
| 4 | Trinn 2: hva klienten sender, og hvem som klassifiserer | Høy | Ny AD-20 |
| 5 | Formen på analyseresultatet (nøkkelordidentitet, sitat, utheving, delta, tittel) | Høy | Ny AD-21 |
| 6 | Grenser: motsier AD-7, IP-identitet, telleenhet, samtidighet | Høy | Stram AD-10 |
| 7 | Feilkontrakten mangler katalog, status, `detaljer` og flere feil | Høy | Stram AD-15 |
| 8 | PDF-utlesing: eget endepunkt eller del av analysen | Høy | Ny AD-22 |
| 9 | Demomodus: testparliste, modusflagg, trinn 2-tilgjengelighet | Høy | Stram AD-7, ny AD-23 |
| 10 | Samlet budsjett for nye forsøk og tidsavbrudd gjennom Next.js | Middels | Stram AD-6/AD-11 |
| 11 | Tilbakevendende gap: Treff-regelen er ikke en ekvivalensrelasjon | Middels | Stram AD-5 |
| 12 | `AnalyseKontekst`: mutasjonsvei og innlogging som laster siden på nytt | Middels | Stram AD-9 |
| 13 | Synonymlisten: eier, format og innlasting | Middels | Ny AD-24 |
| 14 | Ingen rutetabell | Middels | Ny Consistency Convention |
| 15 | Seeding av demokontoen: egen vei eller samme vei som «Lagre» | Middels | Stram AD-14 |
| 16 | Rekkefølgen i analysen (validering → språk → demo-oppslag) | Lav | Del av AD-20/AD-21 |

---

## 1. Tekstnormalisering og fingeravtrykk — Kritisk

**Hull.** AD-7, AD-9 og AD-10 bruker «SHA-256 av …», men ingen sier *av hvilke bytes*. Det er tre separate fingeravtrykk (annonse for nøkkelord, annonse + CV for trinn 2-demo, annonse + CV for grensen), og ingen definisjon av normalisering, tegnkoding eller hvordan to tekster slås sammen.

- **Story A (DemoKlient + innspillingsskript):** leser `stillingsannonse.md` fra disk, `sha256(tekst.encode())` — med CRLF fordi Git på Windows sjekker ut slik. Lagrer `ferdiginnspilt/v1/<hash>.json`.
- **Story B (Demo-skjerm + analyse-API):** sender testparets tekst til en `<textarea>` og poster det studenten ser. Nettleseren har gjort CRLF til LF. `services/analyse` hasher det mottatte. Hashen finnes ikke → `BARE_TESTPAR` for alle fem testparene. SM-3 feiler på sensors maskin, men ikke på en Mac.
- Variant: A hasher `annonse + cv`, B hasher `cv + annonse` eller `annonse + "\n" + cv`. A normaliserer mellomrom (som AD-11 gjør for sitater), B ikke. Æ/ø/å i NFD (macOS kopier/lim) mot NFC.
- Variant: AD-7 sier trinn 2-nøkkelen er «stillingsannonse + CV» — **uten skrivemodus**. Foreslå og Skriv om gir ulike svar, men har samme nøkkel. En byggende sesjon må enten bryte AD-7 (legge til modus) eller lagre bare én av modusene (bryter FR-26).

**Foreslått regel — ny AD-18 Kanonisk tekst og fingeravtrykk:**

> - **Binds:** FR-1, FR-2, FR-10, FR-15, FR-26, NFR-12, AD-7, AD-9, AD-10, AD-11
> - **Rule:** `core/tekst.py` har `kanoniser(tekst: str) -> str`: Unicode NFC, `\r\n` og `\r` → `\n`, fjern BOM og nullbyte, fjern mellomrom på slutten av hver linje, fjern tomme linjer først og sist. API-laget kaller `kanoniser` på alle innkommende tekstfelter (CV, stillingsannonse, lagret CV) før validering, og **all** videre bruk — språk, klassifisering, sitater, sitatkontroll, fingeravtrykk, lagring — bruker den kanoniske teksten. Responsen gir den kanoniske teksten tilbake (`cv`, `annonse`), og frontend erstatter feltinnholdet med den.
> - `core/fingeravtrykk.py` har én funksjon `fingeravtrykk(*deler: str) -> str` = `sha256(json.dumps(list(deler), ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()`. Ingen annen kode kaller `hashlib`. Nøklene er:
>   - nøkkelord-oppslag i demo: `fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse)`
>   - trinn 2-oppslag i demo: `fingeravtrykk("generer", PROMPT_VERSJON, skrivemodus, annonse, cv)`
>   - grense i trinn 2: `fingeravtrykk("grense", annonse, cv)`
> - Innspillingsskriptet og `DemoKlient` leser testpar-filer gjennom `kanoniser`. `.gitattributes` setter `.docs/testdata/** text eol=lf`.

---

## 2. Gjenbruk av nøkkelord er uautentisert — Kritisk

**Hull.** AD-9: klienten sender `annonse_hash` og nøkkelordene; serveren gjenbruker dem «når hashen stemmer med stillingsannonsen i forespørselen». Hashen er en usaltet SHA-256 av en tekst klienten selv har. Klienten kan altså lage hvilken som helst nøkkelordliste og en gyldig hash.

- **Story A (analyse-service):** implementerer AD-9 nøyaktig: `if sha256(annonse) == annonse_hash: bruk klientens nokkelord`.
- **Story B (demo):** stoler på at DemoKlient håndhever FR-26 («egne tekster kan ikke analyseres»). Men med A sin regel kaller ingen DemoKlient når klienten sender egen annonse + selvlaget hash + egne nøkkelord. Egen tekst analyseres i demomodus. I normal modus kan klienten sende 200 nøkkelord på 40 ord hver (ingen validering er nevnt ved gjenbruk), og de går rett inn i trinn 2-prompten.
- Variant: Story A validerer antall (10–15) og form (1–3 ord) ved gjenbruk, story B ikke. Story C lar trinn 2 ta imot nøkkelord fra klienten uten hash i det hele tatt (AD-6 sier bare `generer(…, nokkelord)`).

**Foreslått regel — stram AD-9:**

> Analysesvaret inneholder `nokkelord_token`: en HMAC-SHA256 (nøkkel `JWT_SECRET`, i demo den midlertidige) over `fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse)` og den eksakte nøkkelordlisten (JSON). Ved ny analyse og i trinn 2 sender klienten `nokkelord` og `nokkelord_token`; serveren gjenbruker listen bare hvis tokenet verifiserer mot stillingsannonsen i forespørselen og den mottatte listen. Ellers hentes nye nøkkelord (ny analyse) eller returneres `NOKKELORD_UGYLDIG` (trinn 2). Ingen rute tar imot nøkkelord fra klienten uten gyldig token. `annonse_hash` utgår fra API-et. Token lages og verifiseres bare i `services/analyse.py` via én funksjon.

(Alternativ uten kryptografi: la serveren ikke ta imot nøkkelord i det hele tatt og hente nye fra porten hver gang — bryter FR-10 i normal modus, så HMAC er anbefalt.)

---

## 3. «Lagre»: hvem eier det lagrede resultatet? — Kritisk

**Hull.** AD-12 sier hvordan det lagres (kryptert, `konto_id`), men ikke **hva** som sendes inn og **hvem som regner det ut**. API-et er tilstandsløst (AD-9), så serveren har ikke resultatet når studenten trykker «Lagre».

- **Story A (Resultat-side, «Lagre»-knapp):** poster hele `AnalyseResultat` slik frontend har det i `AnalyseKontekst`, pluss trinn 2-tekst. `services/historikk` krypterer og lagrer. Ingen AD forbyr det.
- **Story B (historikk-service):** forventer `{cv, annonse, nokkelord, navn}` og regner klassifisering og score på nytt i `core` (AD-4: «finnes bare i core»). Trinn 2-tekst tar den ikke imot, fordi den ikke kan regnes på nytt.
- Resultat: A og B kan ikke snakke sammen. Med A kan klienten lagre en forfalsket score (lagret verdi ikke regnet av core); med B forsvinner trinn 2-teksten FR-19 krever.
- Varianter med to eiere:
  - Lagre to ganger (først på Resultat, så etter trinn 2 på Forbedre): A lager ny `ANALYSE`-rad hver gang, B oppdaterer. Historikken viser duplikater for den ene, og FR-21 teller samme gap to ganger.
  - `LAGRET_CV`: A lager en ny rad ved hver «Lagre»; B gjenbruker raden når teksten er lik — men AD-12 tillater ingen ukryptert hash å slå opp på, så B må dekryptere alle CV-er. «Analyser lagret CV mot ny annonse»: A sender `lagret_cv_id` til `/api/analyse` (gjør trinn 1 avhengig av innlogging og lagring), B henter teksten til klienten og poster den som vanlig.
  - Slett lagret CV (FR-23) mens analyser peker på den (ERD «brukt i»): A kaskadesletter analysene, B setter `lagret_cv_id = NULL` og beholder analysene med sitater fra CV-en — som da fortsatt ligger lagret.
  - «Åpne» en lagret analyse: A viser lagret øyeblikksbilde, B regner på nytt fra lagret CV og nøkkelord (gir annet resultat hvis synonymlisten er endret).

**Foreslått regel — ny AD-19 Lagringsflyt:**

> - **Binds:** FR-19–FR-23, FR-27, AD-4, AD-12
> - **Rule:** `POST /api/analyser` tar imot `{navn, cv, annonse, nokkelord, nokkelord_token, lagret_cv_id?, trinn2: [Trinn2Svar]}`. Serveren verifiserer tokenet (AD-9), regner analysen på nytt med `core` og lagrer **serverens** `AnalyseResultat` som øyeblikksbilde; klientens score eller klassifisering tas aldri imot. Hver `Trinn2Svar` kontrolleres på nytt med `core/sitatkontroll.py` mot den lagrede CV-en og avvises med `SITATKONTROLL_FEILET` hvis den ikke består.
> - «Lagre» lager alltid én ny `ANALYSE`-rad. Lagre på nytt etter trinn 2 i samme økt oppdaterer raden hvis klienten sender `analyse_id` fra forrige lagring (`PUT /api/analyser/{id}`); ellers ny rad. `AnalyseKontekst` holder `analyse_id` etter første lagring.
> - Hver `ANALYSE` peker på nøyaktig én `LAGRET_CV`. `lagret_cv_id` gjenbrukes bare hvis den tilhører kontoen og den dekrypterte teksten er lik `cv` etter `kanoniser`; ellers lages en ny `LAGRET_CV`. Ingen ukryptert hash av innhold lagres.
> - Sletting av en `LAGRET_CV` sletter alle analyser som bruker den, i samme transaksjon; bekreftelsesteksten sier hvor mange.
> - Trinn 1 og 2 tar aldri imot `lagret_cv_id`; klienten henter teksten med `GET /api/cver/{id}` og poster den som vanlig tekst.
> - «Åpne» viser det lagrede øyeblikksbildet uendret; tilbakevendende gap (FR-21) leser klassifiseringene fra øyeblikksbildene.

---

## 4. Trinn 2: hva sendes, og hvem klassifiserer? — Høy

**Hull.** AD-6 gir `generer(oppgave, cv, annonse, nokkelord)`. Sitatkontrollen (AD-11) må vite hvilke nøkkelord som er Ikke funnet. Spinen sier ikke om klassifiseringen kommer fra klienten eller regnes på nytt, eller hva `oppgave` er.

- **Story A (Forbedre-side):** sender hele `AnalyseResultat` (med klassifisering) + skrivemodus, fordi «klienten har det allerede».
- **Story B (forbedre-service):** forventer `{cv, annonse, nokkelord, skrivemodus}` og klassifiserer på nytt. Ser bort fra klassifisering fra klienten.
- Variant: A tolker `oppgave` som `foresla | skriv_om` og gjør ett kall per generering; B tolker `oppgave` som `forslag | brevdisposisjon | omskriving | utkast` og gjør to kall per generering. Da teller B to mot grensen på 3 (AD-10), A én; DemoKlient-opptakene har ulik form.
- Variant: hvem deler søknadsbrevutkastet i setninger og avgjør hvilke som skal markeres (FR-14)? A lar språkmodellen returnere fritekst og frontend splitter på punktum og søker etter Ikke funnet-ord (forretningslogikk i frontend, bryter AD-4 i ånd, men ingen regel nevner markering). B gjør det i `core`.

**Foreslått regel — ny AD-20 Trinn 2-kontrakt:**

> - **Binds:** FR-11–FR-16, FR-26, AD-6, AD-10, AD-11
> - **Rule:** `POST /api/forbedre` tar imot `{cv, annonse, nokkelord, nokkelord_token, skrivemodus}`, aldri klassifisering, score eller sitater fra klienten. Servicen kjører samme løp som trinn 1 (validering, språk, klassifisering i `core`) og kaller så `generer(skrivemodus, cv, annonse, klassifiserte_nokkelord)` **én gang** per generering (pluss høyst ett nytt forsøk, se AD-6/AD-11). `oppgave` i porten heter `skrivemodus` og er `foresla | skriv_om`; ett kall returnerer alt for modusen (forbedringsforslag + brevdisposisjon, eller omskrevet tekst + spørsmål + søknadsbrevutkast).
> - Språkmodellen returnerer søknadsbrevutkastet som `avsnitt[].setninger[]` (strukturert). `core/sitatkontroll.py` setter `markert_nokkelord: str | None` på hver setning; frontend viser bare feltet. Forslag peker på nøkkelord med `nokkelord_indeks` (AD-21), og sitatkontrollen avviser indekser som ikke finnes.

---

## 5. Formen på analyseresultatet — Høy

**Hull.** AD-16 sier at typene genereres fra Pydantic, men ikke hva modellene inneholder. Resultat-siden, Forbedre, «Lagre», historikk og demo-seeding bygger alle på samme form.

- **Nøkkelordidentitet.** A bruker nøkkelordteksten som nøkkel (React `key`, referanse fra trinn 2, delta). B bruker indeks. Språkmodellen kan returnere «Excel» og «excel» i samme liste, eller trinn 2 kan referere «microsoft excel» med annen kasus — A får kollisjoner og bomreferanser.
- **Utheving i sitat (FR-7).** A returnerer `sitat` + `uthev_start`/`uthev_slutt` som Python-indekser (kodepunkter). B (frontend) bruker dem som JS-indekser (UTF-16-enheter). Ved emoji eller andre tegn utenfor BMP i CV-en havner uthevingen feil. C lar frontend søke etter treffordet selv — men bøyningsformen («presentasjoner» for «presentasjon») kjenner bare kjernen.
- **Delta (FR-10).** AD-4 sier «API-et returnerer forrige og ny score», men API-et er tilstandsløst (AD-9) og vet ikke forrige score. A sender `forrige_score` fra klienten og får den ekko-et; B sender forrige CV; C regner delta i frontend (forbudt). «Hvilket nøkkelord som endret status» (EXPERIENCE) er ikke nevnt i noen AD.
- **Stillingstittel.** Resultat viser «Trainee økonomi og regnskap, Nordvik Handel AS», og navnedialogen er forhåndsutfylt med stillingstittel. A ber språkmodellen om tittel i `hent_nokkelord`; B tar første linje i frontend og fjerner `#`. Demo-opptak har bare nøkkelord hvis B antas.
- **Annonseutdrag i gapanalysen** («Annonsen: «Hjelpe til med budsjettering…»»): A ber språkmodellen om utdrag; B finner setningen i kjernen; C viser ingenting.
- **Færre enn 10 nøkkelord (FR-4)** og **ingen nøkkelord (FR-6):** A returnerer feilkode for begge; B returnerer 200 med `merknader: ["FA_NOKKELORD"]` for det første.

**Foreslått regel — ny AD-21 Analysekontrakten:**

> - **Binds:** FR-4–FR-10, FR-19, FR-21, FR-26, AD-4, AD-16
> - **Rule:** `api/skjema.py` definerer `AnalyseResultat` med: `cv`, `annonse` (kanoniske, AD-18), `sprak`, `stillingstittel: str | None`, `nokkelord: list[NokkelordResultat]`, `score: int | None`, `fordeling {treff, delvis_treff, ikke_funnet}`, `gap: list[int]` (indekser), `merknader: list[Merknad]`, `nokkelord_token`, `endring: Endring | None`. `NokkelordResultat` = `{indeks, tekst, klassifisering, sitat: Sitat | None, synonym: str | None, annonse_sitat: Sitat | None}`. `Sitat` = `{deler: [{tekst, uthevet: bool}]}` — segmenter, aldri tegnposisjoner.
> - Nøkkelordidentitet innenfor en analyse er `indeks` (0-basert, rekkefølgen fra porten). Porten fjerner duplikater etter Treff-regelen før indeksene settes. All referanse til nøkkelord (trinn 2, delta, gap) bruker `indeks`.
> - `hent_nokkelord` returnerer `NokkelordSvar {stillingstittel: str | None, nokkelord: list[str]}`; ferdiginnspilte svar har samme form. `annonse_sitat` regnes i `core` med Treff-regelen mot stillingsannonsen.
> - 1–9 nøkkelord gir 200 med `merknader: ["FA_NOKKELORD"]`; 0 nøkkelord gir feilkoden `INGEN_NOKKELORD` (ingen score, NFR-2).
> - Ny analyse sender `forrige_cv` sammen med gyldig `nokkelord_token`; serveren klassifiserer begge CV-ene mot samme liste og fyller `endring = {forrige_score, ny_score, endrede: [{indeks, fra, til}]}`. Frontend regner ingen differanse; `delta` er med i `Endring`.

---

## 6. Grenser: motsigelse, identitet, telleenhet, samtidighet — Høy

**Hull.**

- **Motsigelse med AD-7.** AD-10: grensen «gjelder ikke i demomodus». AD-7: `DEMO_MODE` leses bare i `config.py`, og «resten av koden vet ikke hvilken modus den kjører i». `services/grenser.py` er ikke en adapter. Story A legger `if settings.demo_mode` i `grenser.py` (bryter AD-7). Story B teller også i demo (bryter AD-10, og sensor kan i teorien låses ute av FR-26-testing). Ingen story kan følge begge.
- **IP-identitet.** All trafikk går gjennom Next.js (AD-2). A bruker `request.client.host` — alltid `127.0.0.1`, altså én felles bøtte. B leser `X-Forwarded-For`, som klienten kan sette selv og dermed omgå grensen. Begge «teller per IP».
- **Telleenhet.** Teller et nytt forsøk (NFR-2/AD-11) som et kall mot 20? Teller en mislykket generering mot 3? Telles før eller etter kallet? A reserverer før, B teller etter suksess.
- **Samtidighet.** FastAPI kjører synkrone ruter i trådpool. To samtidige forespørsler ved teller 19 sjekker begge «under 20» og gjør begge kall. NFR-12-testen («kall nr. 21 avvises») består, men grensen holder ikke.

**Foreslått regel — stram AD-10:**

> `services/grenser.py` definerer porten `Grenser` med `reserver_kall(klient_id) -> None` og `reserver_generering(fingeravtrykk) -> None`, som kaster `GRENSE_TIME` / `GRENSE_TRINN2`. `MinneGrenser` sjekker og øker atomisk under én `threading.Lock`; `IngenGrenser` (no-op) velges av oppsettet i demomodus — slik vet grensekoden ikke hvilken modus den kjører i (AD-7). `klient_id` er `request.client.host` og leses i én FastAPI-avhengighet; videresendingshoder leses aldri. Lokalt betyr dette i praksis én felles bøtte, og det er godtatt (NFR-9). Hvert kall til porten, også nye forsøk, reserverer ett av de 20 før kallet. En generering reserverer én av de 3 før første kall, og reservasjonen gis ikke tilbake ved feil. Vinduet er glidende 60 minutter.

---

## 7. Feilkontrakten mangler innhold — Høy

**Hull.** AD-15 gir formen, men ingen katalog. To sesjoner finner på egne navn.

- A: `SPRAK_ULIKT`, `detaljer: {cv: "nb", annonse: "en"}`. B: `ULIKE_SPRAK`, `detaljer: {sprak_cv: "norsk", ...}`. `meldinger.ts` slår opp på kode og finner ingenting.
- «Språk støttes ikke» og «under 30 ord» trenger å vite *hvilket* felt; EXPERIENCE-teksten sier «Annonsen ser ut til…» — men det kan like gjerne være CV-en.
- EXPERIENCE: «oppsummering øverst for flere feil» — kontrakten har én `kode`. A returnerer første feil; B returnerer en liste i `detaljer`.
- A bruker Pydantic `max_length=15000` → FastAPI svarer 422 med `{"detail": [...]}`, utenfor kontrakten. B sjekker i kjernen og svarer `ANNONSE_FOR_LANG`. Frontend får to former.
- NFR-2/NFR-3: EXPERIENCE har én tekst for tidsavbrudd og en annen «etter to mislykkede forsøk». Serveren gjør det nye forsøket selv, så klienten vet ikke antall forsøk. A gir `SPRAKMODELL_FEIL` for alt; B skiller.
- FR-24: A gir 403 for andres analyse, B gir 404. Bare 404 skjuler at den finnes.
- Proxy-feil fra Next.js (HTML 500, se hull 10) er ikke i kontrakten i det hele tatt.

**Foreslått regel — stram AD-15:**

> Svaret er `{"feil": [{"kode", "felt": "annonse" | "cv" | "pdf" | "epost" | "passord" | null, "detaljer": {...}}]}` — en liste, så skjemafeil kan vises samlet. `core/feilkoder.py` er en `StrEnum` med fast HTTP-status per kode, og tabellen ligger der:
> `TOM_TEKST` 400, `ANNONSE_FOR_LANG` 400, `PDF_UGYLDIG` 400 (feil type eller over 5 MB), `PDF_UTEN_TEKST` 422, `SPRAK_ULIKT` 422 (`detaljer: {cv, annonse}` med `nb|en`), `SPRAK_IKKE_STOTTET` 422, `SPRAK_FOR_KORT` 422, `INGEN_NOKKELORD` 422, `BARE_TESTPAR` 422, `NOKKELORD_UGYLDIG` 400, `GRENSE_TIME` 429, `GRENSE_TRINN2` 429, `TIDSAVBRUDD` 504, `UGYLDIG_SVAR` 502 (etter nytt forsøk), `SITATKONTROLL_FEILET` 502 (etter nytt forsøk), `IKKE_INNLOGGET` 401, `FEIL_INNLOGGING` 401, `EPOST_I_BRUK` 409, `SAMTYKKE_MANGLER` 400, `IKKE_FUNNET` 404 (også for andres data, FR-24), `UGYLDIG_FORESPORSEL` 400, `INTERN_FEIL` 500.
> Innholdsgrenser (tom tekst, 15 000 tegn, 5 MB) sjekkes i `core` og gir kodene over; Pydantic-modellene har ingen `max_length` for disse. `main.py` registrerer handlere for `RequestValidationError` (→ `UGYLDIG_FORESPORSEL`) og ukjente unntak (→ `INTERN_FEIL`), slik at FastAPIs `{"detail": …}` aldri når klienten. `frontend/lib/api.ts` gjør ethvert svar som ikke følger kontrakten (også HTML fra Next.js) til `INTERN_FEIL`. Nye koder legges bare til i enumen og i `meldinger.ts` i samme commit; en test sjekker at alle koder har en tekst.

---

## 8. PDF-utlesing: hvem eier den? — Høy

**Hull.** Kapabilitetskartet sier «`frontend` skjema, `adapters/pdf.py`, `services/analyse`», men FR-2 krever at teksten vises *før* analysen. Ingen rute er nevnt.

- **Story A (analyse-API):** `POST /api/analyse` som multipart med `annonse` + `cv_pdf | cv_tekst`; `services/analyse` kaller PDF-adapteren. Teksten kan ikke vises før analysen.
- **Story B (Analyse-skjema):** forventer et eget endepunkt som returnerer tekst, poster så JSON til `/api/analyse`.
- Varianter: «ingen lesbar tekst» — A: tom streng etter `strip()`; B: under 30 ord (blander med FR-3). Filtype: A sjekker `Content-Type`, B sjekker `%PDF-`-magien. 5 MB: A sjekker i frontend (forretningslogikk, AD-4), B i backend. FastAPI-opplasting krever `python-multipart`, som ikke står i stack-tabellen; en sesjon legger den til, en annen bruker base64 i JSON.

**Foreslått regel — ny AD-22 PDF-utlesing:**

> - **Binds:** FR-2, NFR-7, NFR-11
> - **Rule:** `POST /api/cv/pdf` (multipart, felt `fil`) er eneste sted en PDF tas imot. `services/pdf.py` sjekker størrelse (≤ 5 MB, lest i biter, avbrytes ved grensen) og at filen starter med `%PDF-`, og kaller `adapters/pdf.py` (pypdf). Svaret er `{"cv": <kanonisk tekst>}`. Teksten regnes som tom (`PDF_UTEN_TEKST`) når den etter `kanoniser` har færre enn 20 ikke-blanke tegn. Filen lagres aldri på disk og logges aldri. `/api/analyse` tar bare imot tekst (JSON). Frontend kan vise 5 MB-grensen, men backend avgjør. `python-multipart` legges i stack-tabellen.

---

## 9. Demomodus: testparliste, modusflagg og trinn 2-tilgjengelighet — Høy

**Hull.**

- **Hvem lister testparene?** AD-8: testsettet «leses derfra av appen». A (frontend) importerer `.docs/testdata/*/stillingsannonse.md` i en Next.js-serverkomponent med `fs` — teknisk «appen». B lager `GET /api/demo/testpar` i backend. Ingen adapter for testsett står i kildetreet; AD-3 forbyr filsystem i `core`.
- **Metadata.** Demo-kortet viser «fagfelt, annonsetittel, språk». A parser mappenavn (`01-okonomi`) og Markdown-H1; B parser «Språk: norsk» fra `fasit.md`; C lager et manifest.
- **Valg av testpar.** A poster `{testpar_id}` til `/api/analyse` (ny vei bare for demo, i strid med ånden i AD-7). B poster teksten som i normal modus.
- **Modusflagget.** AD-7 nevner «et `demomodus`-flagg i API-et» uten rute. A: `GET /api/status`. B: felt i `/api/konto/meg`. C: felt i hvert analysesvar.
- **Trinn 2 for endret CV.** EXPERIENCE: Forbedre er låst *før* kall, med «Bruk opprinnelig CV». A sammenligner CV-tekst mot original i frontend. B lar trinn 2 feile med `BARE_TESTPAR` og viser feilen etterpå. C legger `trinn2_tilgjengelig` i analysesvaret — men da må tjenesten vite modus (AD-7).
- **Demo-opptak for trinn 2** finnes bare for uendret CV; ny analyse med endret CV, og så tilbake til original CV: fingeravtrykket stemmer igjen bare hvis normaliseringen er lik (hull 1).

**Foreslått regel — stram AD-7 og ny AD-23 Testsett-adapter:**

> AD-7 (tillegg): `GET /api/status` returnerer `{demomodus: bool, prompt_versjon}` og er eneste sted frontend leser modusen. Spørsmålet om trinn 2 er tilgjengelig stilles til porten: `Sprakmodell.har_svar(skrivemodus, annonse, cv) -> bool` (`AnthropicKlient` svarer alltid `True`), og analysesvaret har `trinn2_tilgjengelig: bool` fra denne. Frontend sammenligner aldri tekster selv.
>
> AD-23: `adapters/testsett.py` er eneste kode som leser `.docs/testdata/` (DemoKlient, seeding og tester bruker den). Hvert testpar har `testpar.json` med `{id, fagfelt, stillingstittel, sprak}`; ingenting parses fra Markdown utenom selve teksten. `GET /api/demo/testpar` (bare når porten er DemoKlient; ellers `IKKE_FUNNET`) returnerer `[{id, fagfelt, stillingstittel, sprak, cv, annonse}]` med kanonisk tekst. Frontend poster de samme tekstene til `/api/analyse` som i normal modus; ingen rute tar imot `testpar_id`. Frontend leser aldri filer fra `.docs/`.

---

## 10. Samlet budsjett for nye forsøk og tidsavbrudd — Middels

**Hull.** AD-6: ett nytt forsøk ved feil form (NFR-2) gjøres i services. AD-11: ett nytt forsøk ved feilet sitatkontroll. Ingen sier om de er samme forsøk.

- A legger løkkene inni hverandre: form feiler → nytt forsøk → form ok, sitat feiler → nytt forsøk → form feiler → nytt forsøk. Opptil 4 kall, 4 × 30 s.
- B har ett felles budsjett på 2 kall.
- NFR-3: tidsavbrudd — prøves det på nytt? A ja, B nei. Med A blir ventetiden 60 s.
- Next.js `rewrites` videresender med en egen proxy-tidsgrense (`experimental.proxyTimeout`, standard 30 s i nyere versjoner — verifiser for 16.4). Et trinn 2-kall med nytt forsøk blir kuttet av Next.js med en HTML-feil, utenfor feilkontrakten. Ingen AD eier `next.config.ts` utover videresendingen.

**Foreslått regel — stram AD-6 og AD-11:**

> Hver analyse og hver generering har et budsjett på høyst **2 kall** til porten, felles for feil form (NFR-2) og feilet sitatkontroll (AD-11). Tidsavbrudd (`TIDSAVBRUDD`) prøves ikke på nytt. Er budsjettet brukt opp, returneres koden for siste feil (`UGYLDIG_SVAR` eller `SITATKONTROLL_FEILET`). Løkken ligger i én hjelpefunksjon i `services/`, som både `analyse` og `forbedre` bruker. `next.config.ts` setter proxy-tidsgrensen til minst 75 s.

---

## 11. Tilbakevendende gap: Treff-regelen er ikke en ekvivalensrelasjon — Middels

**Hull.** AD-5: `klassifisering.py` er «eneste sammenligningsregel … også for tilbakevendende gap». Men Treff-regelen er laget for *nøkkelord mot CV-tekst*, og den er asymmetrisk og ikke transitiv: «prosjekt» (norsk, ≥ 5 bokstaver) gir Treff i «prosjektledelse» (første ledd), men «prosjektledelse» gir ikke Treff i «prosjekt».

- **Story A:** grupperer gap grådig: for hvert nytt gap, sammenlign `er_treff(nytt, eksisterende)`. Resultatet avhenger av rekkefølgen analysene leses i.
- **Story B:** bruker `er_treff(a, b) or er_treff(b, a)`. Da teller «prosjekt», «prosjektledelse» og «prosjektplan» som ett gap — «Ikke funnet i 3 av 5» blir feil.
- Ubestemt: hvilken tekst som vises for gruppen («SQL» eller «sql»), om nøkkelord på ulike språk slås sammen, og om synonymlisten brukes (FR-21 sier Treff-regelen; §7 sier Treff og Delvis treff).

**Foreslått regel — stram AD-5:**

> `core/klassifisering.py` har `nokkelord_nokkel(tekst, sprak) -> str` (små bokstaver, NFC, bøyningsendelse fjernet etter samme stammeregel som Treff, uten sammensetningsregelen). To nøkkelord er samme tilbakevendende gap når `(sprak, nokkelord_nokkel)` er lik. Synonymlisten brukes ikke for FR-21. Gruppen vises med teksten fra den nyeste analysen. Fasitsammenligningen i §7 bruker `er_treff(fasit_ord, nokkelord) or synonym(fasit_ord, nokkelord)` og er en egen funksjon.

---

## 12. `AnalyseKontekst`: mutasjonsvei og innlogging — Middels

**Hull.**

- **Hvem endrer konteksten?** Analyse-siden, Resultat, Forbedre, Demo og «Lagre» skriver alle til den. A setter `resultat` direkte med `setState`; B skriver trinn 2-svar inn i `resultat.trinn2`. Endrer studenten CV-en etter trinn 2, viser Forbedre forslag med sitater fra den gamle CV-en, og «Lagre» sender dem (avvises da etter AD-19, men studenten forstår ikke hvorfor).
- **Trinn 2-svar og FR-11-flagget** («før første generering i en økt») er ikke listet i AD-9 som en del av økten.
- **Innlogging.** EXPERIENCE: «Lagre» som utlogget → Registrer / logg inn → tilbake til analysen. AD-9: oppdatering av siden avslutter økten. A gjør innloggingen med `window.location.href = …` eller `router.refresh()` etter at cookien er satt (vanlig mønster for httpOnly-cookies). Konteksten forsvinner, og analysen studenten ville lagre er borte.

**Foreslått regel — stram AD-9:**

> `AnalyseKontekst` endres bare gjennom én `useReducer` med navngitte handlinger (`analyse_fullfort`, `cv_endret`, `annonse_endret`, `trinn2_fullfort`, `ki_info_bekreftet`, `lagret`, `nullstill`). Økten inneholder også trinn 2-svar, `analyse_id` etter lagring og om KI-informasjonen er vist. `cv_endret` og `annonse_endret` tømmer trinn 2-svar og `analyse_id`; `annonse_endret` tømmer også `nokkelord_token`. Innlogging, registrering og utlogging gjøres med `fetch` og klientnavigasjon (`router.push`), aldri med full sideinnlasting eller `router.refresh()`; innlogget tilstand leses på nytt fra `/api/konto/meg`.

---

## 13. Synonymlisten: eier, format og innlasting — Middels

**Hull.** Klassifiseringen (Delvis treff) trenger synonymlisten. Den ligger som Markdown-tabell i `.docs/testdata/synonymliste.md`. AD-3 forbyr `core` å lese filer; AD-8 sier testsettet «bare» ligger i `.docs/testdata/` — men er synonymlisten testsett eller produktdata?

- **Story A:** skriver listen som en Python-`dict` i `core/synonymer.py` (to kopier — AD-8 prøver å hindre nettopp det).
- **Story B:** leser og parser Markdown-tabellen i oppsettet og sender den inn i `klassifiser(…, synonymer)`.
- **Story C (tester):** leser `synonymliste.md` direkte i pytest. Endres Markdown-formatet, går A og C fra hverandre.

**Foreslått regel — ny AD-24 Synonymlisten:**

> Synonymlisten er produktdata og ligger i `backend/app/core/synonymer.json` (`{"nb": [[a, b], …], "en": [...]}`), lastet med `importlib.resources` som en del av pakken — en pakkeressurs, ikke en fil kjernen åpner. `.docs/testdata/synonymliste.md` er dokumentasjonen og begrunnelsen; en test sjekker at parene i Markdown-fila og JSON-fila er like. Ingen annen kode har synonympar.

(Alternativ: oppsettet leser fila og injiserer den — men da må `core`-tester også gjøre det; JSON som pakkeressurs er enklere.)

---

## 14. Ingen rutetabell — Middels

**Hull.** Rutenavn er ikke låst. A lager `/api/analyse`, B kaller `/api/analyser`; A `/api/konto/logg-inn`, B `/api/auth/login`. AD-16 genererer typer, men ikke stier som klientkode bruker.

**Foreslått tillegg i Consistency Conventions:**

> | Ruter | `GET /api/status` · `POST /api/cv/pdf` · `POST /api/analyse` · `POST /api/forbedre` · `GET /api/demo/testpar` · `POST /api/konto` (registrer) · `POST /api/konto/logg-inn` · `POST /api/konto/logg-ut` · `GET /api/konto/meg` · `DELETE /api/konto` · `GET/POST /api/analyser` · `GET/PUT/DELETE /api/analyser/{id}` · `GET /api/cver` · `GET/DELETE /api/cver/{id}` · `GET /api/gap` · `GET /api/mine-data`. Substantiv i flertall for samlinger, norsk uten æøå. Nye ruter legges inn i denne tabellen. |

---

## 15. Seeding av demokontoen — Middels

**Hull.** AD-14: demokontoen «seedes med historikk fra testsettet». Ingen eier.

- **Story A:** `main.py` skriver rader direkte med SQLAlchemy (bryter AD-12 «bare `adapters/lagring/` bruker SQLAlchemy» — eller flyttes til et skript i `lagring/` som lager egen JSON-form for `resultat`).
- **Story B:** historikk-servicen forventer øyeblikksbilder i `AnalyseResultat`-formen (AD-19/AD-21). A sine rader kan ikke åpnes.
- Ubestemt: demokontoens e-post og passord (README må ha dem), om historikken har trinn 2-tekst, og hvor mange analyser (FR-21 krever minst to for tilbakevendende gap).

**Foreslått regel — stram AD-14:**

> Seeding kjøres av `services/historikk.seed_demokonto()` ved oppstart i demomodus, via samme funksjon som `POST /api/analyser` (analyse med DemoKlient, så lagring). Demokontoen er `demo@seksti-sju.local` / `demo1234` (konstanter i `config.py`, gjentatt i README), med én lagret analyse per testpar uten trinn 2-tekst, slik at minst ett gap går igjen.

---

## 16. Rekkefølgen i analysen — Lav

**Hull.** Kanttilfellene skal «virke i demomodus» (`kanttilfeller/README.md`). Tysk annonse i demomodus: A slår opp i DemoKlient først og gir `BARE_TESTPAR`; B kjører språkkontroll først og gir `SPRAK_IKKE_STOTTET`. (Med testparvalg i stedet for frie felt kan kanttilfellene i praksis bare nås via API eller tester, men testene vil uenige.)

**Foreslått regel (del av AD-20/AD-21):**

> Analysen går alltid i denne rekkefølgen: `kanoniser` → innholdsgrenser → språk (begge tekster) → gjenbruk av nøkkelord (token) eller `reserver_kall` + `hent_nokkelord` → klassifisering → score → `endring`. Samme rekkefølge i begge moduser og i trinn 2 (før `reserver_generering` og `generer`).

---

## Ting spinen gjør bra (ikke angrep)

- Porten for språkmodellen med to operasjoner og CV-en utenfor trinn 1 er tydelig og testbar (NFR-11).
- `konto_id` som påkrevd argument i alle lagringsfunksjoner lukker FR-24 strukturelt.
- Feilkontrakt med kode i backend og tekst i frontend er riktig retning; den trenger bare innhold (hull 7).
- AD-17 har en konkret test.

## Anbefalt rekkefølge for å lukke hullene

1. AD-18 (kanonisering og fingeravtrykk) og `.gitattributes` — blokkerer demomodus og SM-3.
2. AD-21 (analysekontrakten) og stram AD-9 (token) — alle trinn 1-, trinn 2- og trinn 3-stories bygger på disse.
3. Stram AD-15 (feilkatalog) og rutetabellen — før første frontend-story.
4. AD-20, AD-22, AD-23 og stram AD-7/AD-10 — før trinn 2- og demo-stories.
5. AD-19, stram AD-14 og AD-5 (FR-21) — før trinn 3.
