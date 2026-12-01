---
title: "Produktbeskrivelse: CV- og søknadsassistent for studenter"
status: final
created: 2026-09-18
updated: 2026-12-01
---

# Produktbeskrivelse: CV- og søknadsassistent for studenter

> Briefen er grunnlaget for [PRD-en](../../prds/prd-Seksti-sju-2026-11-02/prd.md). Der PRD-en er mer presis eller avviker, er det PRD-en som gjelder.

## Sammendrag

Studenter som søker jobb og internship møter et misforhold: hver utlysning ønsker et søknadsbrev og en CV tilpasset sitt eget språk og sine egne krav, men de fleste studenter skriver én generisk versjon og gjenbruker den overalt. Samtidig er KI allerede dypt forankret på den andre siden av ansettelsesprosessen — screening, rangering og filtrering av søknader — og studenter får sjelden se hvordan dette maskineriet faktisk leser det de sender inn.

Dette verktøyet tetter begge hullene. En student limer inn en stillingsannonse og legger inn CV-en sin. Verktøyet viser nøkkelord for nøkkelord hva stillingsannonsen ber om, hva CV-en viser og hva som mangler, og regner ut en score etter en enkel og åpen regel. Scoren etterligner ikke et bestemt ATS (søkersporingssystem); den viser hvordan nøkkelordbasert sortering fungerer i prinsippet. Deretter kan studenten få forbedringsforslag til CV-en og hjelp med søknadsbrevet, enten som forslag studenten skriver inn selv eller som omskrevet tekst. Ingenting blir diktet opp.

Analysen og skrivehjelpen lagrer ingenting. Først i trinn 3 kan studenten opprette en konto og lagre CV-er og analyser. Fordi dette er personopplysninger, er samtykke, kryptert lagring og sletting krav fra første dag lagring finnes — ikke noe som ettermonteres.

Dette er avgrenset som et kurs-/porteføljenivå-prosjekt i IBE160 — grundighet tilpasset et solid studentprosjekt eller en avsluttende oppgave, ikke en investor- eller bedriftscompliance-leveranse.

## Problemet

Studenter som søker jobb i dag gjør typisk følgende:

- Skriver én CV og én søknadsbrevmal, og redigerer den lett per søknad — fordi å skreddersy hver innsending manuelt er tidkrevende og gevinsten per annonse er usikker.
- Har ingen innsikt i *hvorfor* en søknad blir filtrert bort. Tilbakemelding, når den i det hele tatt kommer, er et generisk avslag — ikke "CV-en din manglet nøkkelordet X" eller "denne annonsen screener på kvalifikasjonen Y som du ikke har oppgitt."
- Vet ikke hva et ATS (Applicant Tracking System / søkersporingssystem) faktisk gjør med innsendingen deres. KI-systemene som utfører filtreringen er ugjennomsiktige for dem som blir filtrert.
- Møter dette spesielt som studenter: tynn arbeidserfaring betyr at hver søknad må jobbe hardere for å koble den lille erfaringen de har til det annonsen ber om — nettopp den typen hull-identifisering og formuleringsarbeid som er mest tungvint å gjøre manuelt, per annonse, i stort volum.

Kostnaden ved dagens praksis er søknader som teknisk sett er sendt inn, men dårlig tilpasset — både til den menneskelige leseren og til det automatiserte filteret som ofte leser den først.

## Løsningen

Et verktøy som tar en students CV og en målrettet stillingsannonse og produserer, per søknad:

- En gapanalyse: nøkkelord stillingsannonsen ber om som CV-en ikke viser.
- En nøkkelordscore etter en dokumentert regel, med forklaring av hvorfor hvert nøkkelord traff eller ikke.
- Konkrete forbedringsforslag til CV-en for den aktuelle stillingsannonsen.
- Hjelp med søknadsbrevet: en disposisjon eller et utkast.

I stedet for et ett-klikks "generer og send inn"-verktøy forblir studenten beslutningstaker. Studenten velger skrivemodus før hver generering: **Foreslå** (verktøyet foreslår, studenten skriver) eller **Skriv om** (verktøyet skriver tekst studenten kan bruke). Teksten kopieres inn i studentens egen CV og eget søknadsbrev. Tonen er nøytral og profesjonell i v1. Verktøyets rolle ligner kvalitativt mer på en coach med innsyn i filtreringsmekanikken enn en spøkelsesskribent.

## Hva som gjør dette annerledes

Kjernemekanikken her — CV/stillingsannonse-matching, ATS-scoring, gapanalyse, KI-utkast til søknadsbrev — er **ikke ny**. Dette er en overfylt kategori: Teal, Rezi, Kickresume, Jobscan, Enhancv og Resume Worded gjør alle versjoner av dette internasjonalt, og norske markedsverktøy finnes allerede og gjør stort sett det samme på norsk (Jobbki, Cvenn, SøknadGPT/cvcv.no). Enhver beskrivelse som later som noe annet ville vært uærlig om den faktiske konkurransesituasjonen.

Det som skiller dette verktøyet:

- **En reell pedagogisk vinkling, som er kjernen i produktet, ikke bare pynt.** Verktøyet produserer ikke bare et resultat — det viser studenten *hvordan* nøkkelordbasert filtrering fungerer i prinsippet: det synliggjør *hvorfor* et nøkkelord traff eller ikke, ikke bare en poengsum. Dette er et grunnleggende annerledes produkt enn "lim inn CV + stillingsannonse → få et brev", og er utformet eksplisitt for dette, ikke behandlet som en ettertanke.
- En tillitsbasert datahistorie (kryptert lagring, klar retensjons-/slettingspraksis, GDPR-tilpasset håndtering) som et eksplisitt salgsargument overfor et studentpublikum som overleverer CV-er og søknadshistorikk — i stedet for den implisitte, uuttalte holdningen de fleste konkurrenter har. I analysen sendes bare stillingsannonsen til språkmodellen; CV-en forlater ikke appen.
- **Laget for norske studenter**: grensesnitt på norsk, støtte for stillingsannonser og CV-er på norsk eller engelsk, og et testsett hentet fra norske fagfelt og stillinger, ikke en generisk internasjonal kontekst.

## Hvem dette er for

**Primærbruker: norske studenter** som aktivt søker jobb/internship, søker på flere annonser og for øyeblikket gjenbruker generisk materiale fordi tilpasning per annonse er for tidkrevende å gjøre manuelt. Produktet har norsk grensesnitt, håndterer stillingsannonser og CV-er på norsk eller engelsk, og har GDPR-håndtering rettet mot et norsk publikum.

Generell på tvers av fagfelt — ingen spesifikk studieretning eller institusjon er målgruppen.

Suksess for denne brukeren: de sender inn en søknad som er reelt sterkere — mer spesifikt tilpasset annonsen, med reelle hull identifisert i stedet for tildekket — og de sitter igjen med forståelse for *hvorfor* den er sterkere, ikke bare har overlatt oppgaven til en svart boks.

## Suksesskriterier

- Brukere kan gå fra CV + stillingsannonse til et brukbart utkast til skreddersydd søknadsbrev, CV-forslag og en gapanalyse i én økt.
- For det faste settet på 5 forhåndsdefinerte test-par av CV og stillingsannonse (se "Testsett" under), finner gapanalysen minst 4 av 5 forhåndsdefinerte gap per par, og nøkkelordscoren beregnes etter scoringsregelen definert under — ikke en påstand om å etterligne et reelt ATS, som verken kan verifiseres eller kontrolleres.
- Ingen kvalifikasjon eller erfaring dikteres opp i generert innhold som ikke kan spores tilbake til kilde-CV-en: for hvert av de 5 testparene skal hvert forbedringsforslag, hver omskrevne tekst, hvert erfaringspunkt i brevdisposisjonen og hvert avsnitt i søknadsbrevutkastet vise minst ett sitat som står ordrett i kilde-CV-en, og setninger som nevner et nøkkelord som ikke står i CV-en, markeres (PRD FR-13–FR-15, SM-2) — dette er en hard korrekthetsgrense, ikke en ambisjon, gitt den dokumenterte hallusinasjonsrisikoen i denne produktkategorien.
- En bruker kan slette all sin lagrede data (CV-er, søknadshistorikk og analyser) via kontoinnstillingene, og et direkte databaseoppslag etter sletting viser at dataen er borte.
- En sensor kan starte appen lokalt etter README, i demomodus (se "Demomodus og kjørbarhet" under), og se resultatet for de 5 testparene uten gruppens egne API-nøkler eller betalte kontoer.

De endelige, målbare kriteriene står i PRD §10 (SM-1 til SM-9, med motmål).

### Scoringsregel for nøkkelord

Fordi reelle ATS-er er proprietære og ukjente, bruker verktøyet sin egen, dokumenterte regel i stedet for å late som den reproduserer en bestemt leverandørs algoritme:

1. **Nøkkelordutvinning**: for hver stillingsannonse hentes 10–15 krav-nøkkelord (ferdigheter, verktøy, kvalifikasjoner) ut med ett språkmodellkall mot en fast, lagret prompt-mal. Nøkkelordene lagres som en liste, synlig for studenten. Bare stillingsannonsen sendes til språkmodellen; klassifisering og score gjøres i kode.
2. **Klassifisering mot CV-en**: hvert nøkkelord sjekkes mot CV-teksten og klassifiseres som:
   - **Treff** — nøkkelordet står som helt ord i CV-en, uavhengig av store og små bokstaver og med bøyningsendelser (presisert i PRD FR-5), med sitat fra CV-en som bevis.
   - **Delvis treff** — funnet via en liten, dokumentert synonym-/forkortelsesliste (f.eks. "JS" ↔ "JavaScript"), se [synonymliste.md](../../../testdata/synonymliste.md).
   - **Ikke funnet** — ingen forekomst; dette utgjør gapanalysen.
3. **Score** = (antall treff + 0,5 × antall delvise treff) ÷ totalt antall nøkkelord × 100, avrundet til heltall der halvveis rundes opp.
4. **Forklaring**: for hvert nøkkelord vises klassifiseringen og (ved treff/delvis treff) sitatet fra CV-en som utløste den — dette er mekanismen bak "hvorfor traff et nøkkelord eller ikke" i den pedagogiske vinklingen.

### Testsett

Testsettet ligger i `.docs/testdata/`: fem fiktive CV/stillingsannonse-par fra økonomi, informatikk, sykepleie, ingeniørfag og lærerutdanning, der to er på engelsk, hvert med en fasit over forventede gap. I tillegg finnes kanttilfeller (ulike språk, et tredje språk, kort tekst og PDF uten tekst) og en synonymliste. Det samme settet brukes til: scoringsregel-testene over, demomodus (se under), og manuell kvalitetskontroll av språkmodellens output gjennom prosjektet.

## Omfang

Omfanget er delt i trinn etter tilbakemelding om at den opprinnelige v1 var for stor til å bli ferdig og stabil på ett semester. Hvert trinn bygges først når det forrige er ferdig og stabilt.

**Trinn 1 — kjernen i v1 (må være ferdig og stabil før resten bygges):**
- Input: én CV (limt inn som tekst, eller PDF-opplasting) og én stillingsannonse (limt inn som tekst).
- Språkkontroll: CV og stillingsannonse må være på samme språk, norsk eller engelsk.
- Output: gapanalyse (kvalifikasjoner annonsen ber om som CV-en ikke viser) og nøkkelordscore, med forklaring av *hvorfor* hvert nøkkelord traff eller ikke — den pedagogiske vinklingen som er kjernen i produktet.
- Ingen kontosystem og ingen lagring i dette trinnet: analysen er statsløs. Det holder personvernrisikoen og kompleksiteten nede til lagring er en bevisst, dokumentert beslutning (se trinn 3).

**Trinn 2 — bygges etter at trinn 1 er ferdig og stabilt:**
- Hjelp med søknadsbrevet (disposisjon eller utkast) og CV-forbedringsforslag.
- Valg av skrivemodus, Foreslå eller Skriv om (se beslutningene under) — produktets "coach, ikke spøkelsesskribent"-posisjon gjøres om til en faktisk valgmulighet her.

**Trinn 3 — bygges etter at trinn 2 er ferdig og stabilt:**
- Kontosystem med innlogging og kryptert lagring av CV-er og søknadshistorikk, med gjenbruk av lagret CV og oversikt over gap som går igjen på tvers av søknadene.

**Frist og kuttregel:** Levering er 2026-12-16. Trinn 3 leveres som en helhet eller ikke i det hele tatt, og kuttes hvis trinn 2 ikke er ferdig innen 2026-12-10 (se PRD §9.1).

**Beslutninger (tatt i PRD-en):**
- **Grad av omskriving versus forslag** (trinn 2): skrivemodusen Foreslå eller Skriv om velges før hver generering; Foreslå er forhåndsvalgt.
- **Utdataformat for filer** (trinn 2): ingen nedlasting til fil; studenten kopierer teksten.
- **Språk-/stilnivå**: norsk eller engelsk, nøytral og profesjonell tone, ingen tonevalg i v1.
- **Lagring i trinn 3**: kryptert, til studenten selv sletter den (se Data og personvern).

**Utenfor omfang for v1** (flyttet ut etter tilbakemelding om at disse gjør kjernen unødig krevende å få pålitelig): direkte innsending/auto-søking til jobbportaler, funksjoner rettet mot arbeidsgivere/rekrutterere, flerspråklig CV-oversettelse, native mobilapp, URL-skraping av stillingsannonser (kun lim inn tekst), opplasting i DOC-format, nedlasting og eksport til fil, tonevalg, innlogging med Feide eller Google, e-postbekreftelse og tilbakestilling av passord, tidligere søknadsbrev som kontekst, automatisk sletting etter inaktivitet.

## Demomodus og kjørbarhet

Lagt til etter tilbakemelding om at appen må kunne kjøres av en sensor lokalt, uten gruppens egne API-nøkler, betalte kontoer eller tilgang til gruppens infrastruktur:

- En `DEMO_MODE`-miljøvariabel lar appen kjøre mot lagrede, ferdiginnspilte språkmodell-svar for de 5 faste testparene (se Testsett over) i stedet for å kalle en ekte LLM-API. Dette gjør det mulig å starte og bruke trinn 1 og trinn 2 med begge skrivemodusene uten noen nøkkel.
- Et synlig banner viser at appen kjører i demomodus. Egne tekster kan ikke analyseres i demomodus.
- `.env.example` i repoet lister alle miljøvariabler appen bruker, med placeholder-verdier, inkludert hvordan `DEMO_MODE` skrus på.
- README beskriver to oppstartsveier: demomodus (ingen nøkler, bruker testparene) og normal modus (krever en egen LLM-API-nøkkel som brukeren selv setter inn).
- I demomodus finnes en demokonto med historikk fra testsettet, slik at historikkfunksjonen i trinn 3 kan vises uten at sensor må registrere en konto eller legge inn ekte data. Innloggingsdetaljene står i README.

## Data og personvern

Trukket frem som egen seksjon fordi brukeren flagget dette direkte, og forskningsgrunnlaget for denne beskrivelsen bekrefter at det er bærende, ikke en avkrysningsboks:

- CV-er og søknadshistorikk er personopplysninger. Kryptert lagring og autentisert tilgang (begge angitt som krav) er minimumsstandarden, ikke taket.
- Brukerne er i Norge/EU, så GDPR gjelder konkret: et rettslig grunnlag, dataminimering, en tydelig slettingspraksis og informasjon til brukerne om underleverandøren som behandler CV-ene.
- **Trinn 1:** Ingenting lagres, og bare stillingsannonsen sendes til språkmodellen.
- **Trinn 2:** CV-en og stillingsannonsen sendes til språkmodellen (Anthropic Claude Haiku 5.5). Studenten får vite det før første generering.
- **Trinn 3:** Behandlingsgrunnlaget er samtykke. Data lagres kryptert til studenten sletter dem, og studenten kan se alt som er lagret.
- **Avgjort:** Spenningen mellom lagring for "tidligere søknader" og dataminimering er løst med lagring til studenten selv sletter, uten automatisk sletting. Dette er et bevisst valg for kurset og bør vurderes på nytt før eventuell bruk utenfor kurset.

## Visjon — om seks måneder

Om seks måneder er dette et verktøy norske studenter faktisk kommer tilbake til gjennom en hel jobbsøkerprosess — ikke en engangsgenerator de prøver én gang, men noe som brukes søknad etter søknad fordi det holder på reell kontekst: hva som er prøvd og hvor de tilbakevendende hullene er. På sikt kan verktøyet også la studenten registrere hvilke søknader som førte til intervju; det er ikke med i v1. Den pedagogiske vinklingen er en synlig, distinkt del av opplevelsen, ikke en fotnote — å bruke verktøyet lærer studenten noe konkret om hvordan nøkkelordbasert sortering i rekruttering fungerer, hver gang de bruker det. Tillit til hvordan dataene deres håndteres (kryptering, klar retensjon, ingen overraskende bruk av CV-en deres) er en del av grunnen til at de kommer tilbake, ikke bare kvaliteten på skrivingen.

---

## Åpne punkter for brukeren

Ingen åpne punkter står igjen i briefen. Retensjon er avgjort (se Data og personvern). Rammen er IBE160, med levering 2026-12-16. Gjenstående spørsmål står i PRD §11.
