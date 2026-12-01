---
title: "EXPERIENCE: CV- og søknadsassistent"
status: final
created: 2026-11-25
updated: 2026-12-01
sources:
  - ../../prds/prd-Seksti-sju-2026-11-02/prd.md
---

# Seksti-sju: Experience Spine

> Følger [DESIGN.md](DESIGN.md) for utseende. Denne filen eier oppførsel. PRD-krav vises til med id (FR-, NFR-, UJ-) og gjentas ikke. Komposisjonsreferanse: [mockups/direction-myke-kort.html](mockups/direction-myke-kort.html). **Spinene (DESIGN.md og denne filen) vinner over mocken ved konflikt.**

## Foundation

Responsiv webapp (NFR-9). Mobil er like viktig som PC: minste bredde 375 px, ingen horisontal rulling på noen side, og alle flyter skal kunne fullføres med tommel på mobil. Oppdaterte Chrome, Firefox og Edge. Ikke en native app. Intet UI-system er navngitt; DESIGN.md er den visuelle identiteten. Grensesnittet er på norsk bokmål (NFR-8), du-form; nøkkelord, sitater og tekst fra trinn 2 står på språket til CV-en og annonsen, og merkes `lang="en"` når de er engelske.

Brytepunkt: containerbredde 700 px (se `{spacing.page-max}` og DESIGN.md, Layout & Spacing). Under 700 px: én kolonne og fast fanelinje nederst. Over: toppfelt med navigasjon.

Lys/mørk: følger enheten (`prefers-color-scheme`). En bryter i menyen lar studenten overstyre; valget huskes i nettleseren (ikke på kontoen, ikke på serveren). Bryteren har tre valg: «Følg enheten», «Lys» og «Mørk», slik at overstyringen kan oppheves.

## Information Architecture

| Skjerm | Når | Innlogging | Nås fra | Formål (PRD) |
|---|---|---|---|---|
| **Analyse** (inndata) | Startside | Nei | Fane/lenke «Analyse», appen åpnes | Lime inn stillingsannonse og CV, laste opp PDF, språkkontroll, starte analyse (FR-1, FR-2, FR-3, FR-4) |
| **Resultat** | Trinn 1 | Nei | «Analyser»; «Analyser på nytt» | Score, fordeling, nøkkelord etter status, gapanalyse (FR-5 til FR-8, FR-10) |
| **Slik regnes scoren** | Trinn 1 | Nei | Lenke på Resultat og i Meny | Regel, formel, regneeksempel (FR-9) |
| **Forbedre** | Trinn 2 | Nei | «Forbedre CV og brev» på Resultat | Skrivemodus, forslag/omskriving, brevdisposisjon/utkast, kopiering (FR-11 til FR-16) |
| **Registrer / logg inn** | Trinn 3 | Nei | Meny, fane «Logg inn», «Lagre» som utlogget | Konto med samtykke, innlogging (FR-17, FR-18) |
| **Historikk** | Trinn 3 | **Ja** | Fane «Historikk» | Lagrede analyser, ny analyse med lagret CV, tilbakevendende gap (FR-19 til FR-21) |
| **Mine data** | Trinn 3 | **Ja** | Fane «Mine data» | Alt som er lagret, sletting av analyse, CV og konto (FR-22, FR-23) |
| **Demo** (testparvalg) | Bare i demomodus | Nei | Erstatter inndata-delen av Analyse | Velge ett av fem testpar (FR-25, FR-26) |

Nøkkelord, gapanalyse og sitater er deler av Resultat, ikke egne skjermer.

**Navigasjon.** Mobil (under 700 px): fast fanelinje nederst (`{components.bottom-tab-bar}`). Utlogget: **Analyse** og **Logg inn**. Innlogget: **Analyse**, **Historikk**, **Mine data** (de to siste finnes bare innlogget). «Logg inn» er fane nummer to for utloggede, slik at fanelinjen aldri har én enkelt fane. Øverst: toppfelt (`{components.top-bar}`) med ordmerke og «Meny». Menyen inneholder «Slik regnes scoren», utseende (lys/mørk-bryteren), «Logg inn/Logg ut» (FR-18).
Desktop (700 px og over): ingen fanelinje. Toppfeltet har ordmerke, lenkene Analyse, (Historikk, Mine data bare innlogget), «Slik regnes scoren», og «Meny» med samme innhold som på mobil. Resultat og Forbedre er undersider av Analyse og holder «Analyse» aktiv. Demo-banneret ligger over toppfeltet på alle skjermer i demomodus (FR-25).

Utlogget bruker får aldri en blindvei: «Lagre» uten innlogging leder til Registrer / logg inn og tilbake til analysen (trinn 1 og 2 virker uten konto, FR-17-beskrivelsen).

Se «Skisse av resultatsiden» under for komposisjon.

## Voice and Tone

Du-form, vennlig og kort. Ett budskap per melding, hva som skjedde, så hva du kan gjøre. Ingen utropstegn, ingen skyld på studenten, ingen «oops». Tekniske ord (språkmodell, ATS) forklares første gang. Tonen for øvrig lever i DESIGN.md, Brand & Style.

| Situasjon (PRD) | Tekst |
|---|---|
| Tomt annonsefelt (FR-1) | «Lim inn stillingsannonsen først.» |
| Tomt CV-felt (FR-1/FR-2) | «Legg inn CV-en din først, som tekst eller PDF.» |
| Annonse over 15 000 tegn (FR-1) | «Annonsen er for lang (over 15 000 tegn). Korte den ned til kravene og det du skal gjøre.» |
| Skannet PDF (FR-2) | «Fant ingen tekst i PDF-en. Den ser ut som et skannet bilde. Lim inn CV-en som tekst i stedet.» |
| Feil filtype eller over 5 MB (FR-2) | «Bare PDF-filer under 5 MB kan lastes opp.» |
| Ulike språk (FR-3) | «CV-en er på norsk, og annonsen er på engelsk. Seksti-sju sammenligner bare tekster på samme språk. Lim inn CV-en på engelsk, eller velg en norsk annonse.» (språkene settes inn etter funn) |
| Språk støttes ikke (FR-3) | «Annonsen ser ut til å være på et språk vi ikke støtter. Seksti-sju støtter norsk og engelsk.» |
| Under 30 ord (FR-3) | «Teksten er for kort til at vi kan se hvilket språk den er på. Skriv minst 30 ord.» |
| Færre enn 10 krav (FR-4) | «Annonsen har få konkrete krav. Her er de vi fant.» |
| Tidsavbrudd / uventet svar (NFR-2, NFR-3) | «Svaret tok for lang tid. Ingenting er lagret. Prøv igjen.» Knapp: «Prøv igjen». Etter to mislykkede forsøk: «Vi fikk ikke et svar vi kan bruke. Prøv igjen om litt.» |
| Ingen nøkkelord (FR-6) | «Vi fant ingen nøkkelord i annonsen, så det vises ingen score. Sjekk at du har limt inn hele annonsen.» |
| Grensen for kall nådd (NFR-12) | «Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen.» I trinn 2: «Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.» |
| Demomodus-banner (FR-25) | «Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.» |
| Egen tekst i demomodus (FR-26) | «I demomodus kan du bare analysere testparene. Velg et av dem.» |
| KI-informasjon før første generering (FR-11) | «Før vi lager noe: CV-en og stillingsannonsen din sendes til språkmodellen Claude Haiku 5.5 fra Anthropic. Det skjer bare når du ber om forslag eller tekst. Vi skriver aldri inn erfaring som ikke står i CV-en.» Knapp: «Forstått, lag forslag» (i demomodus: «Ingenting sendes i demomodus.») |
| Spørsmål for nøkkelord som ikke er funnet (FR-12) | «Har du erfaring med Power BI? Legg det i så fall til selv.» |
| Setning som må vurderes (FR-14) | «Denne setningen nevner «SQL», som ikke står i CV-en. Behold den bare hvis det stemmer.» |
| Sitatkontroll feilet to ganger (FR-15) | «Vi klarte ikke å lage tekst som holder seg til CV-en din. Prøv igjen.» |
| Samtykke ved registrering (FR-17) | Overskrift: «Dette lagrer vi». Tekst: «CV-er, stillingsannonser og resultater lagres kryptert, til du selv sletter dem. Når du ber om forslag, sendes teksten til språkmodellen. Du kan se alt som er lagret og slette det når som helst.» Avkrysning: «Jeg har lest dette og samtykker.» |
| Feil innlogging (FR-18) | «Feil e-post eller passord.» (alltid samme tekst) |
| Bekreft sletting av analyse (FR-23) | «Slette analysen «Trainee økonomi»? Det kan ikke angres.» Knapper: «Slett» / «Avbryt». |
| Bekreft sletting av konto (FR-23) | «Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.» Knapper: «Slett alt» / «Avbryt». |
| Kopiert (FR-16) | Knappen blir «Kopiert» i 2 sekunder. |
| Overskrifter på Forbedre | «Forbedre CV og brev», «Skrivemodus», «Forslag til CV-en», «Spørsmål om det som mangler», «Omskrevne tekster», «Fra CV-en» / «Omskrevet», «Bygger på:». Modusene: «Foreslå: du får råd og skriver selv» og «Skriv om: du får tekst du kan bruke». Hjelp under valget: «Du kan bytte før hver generering.» |
| Hjelpetekster på Analyse | Overskrift «Analyse». PDF-felt: «Bare PDF, under 5 MB.» Etter opplasting: «Dette leste vi ut av PDF-en. Rett det som er feil.» Annonsefelt: «Lim inn hele annonsen.» |

## Component Patterns

Oppførsel. Visuelle spesifikasjoner i DESIGN.md, Components.

| Komponent | Bruk | Regler |
|---|---|---|
| `{components.text-area}` | Annonse, CV, lagret CV | Etikett alltid synlig. Tegnteller på annonsefeltet mot 15 000. Feil vises under feltet med ikon, tekst og fokus flyttes til feltet. CV-felt kan redigeres fritt etter PDF-opplasting (FR-2). |
| `{components.file-drop}` | CV som PDF | Bare PDF, maks 5 MB. Klikk, tastatur (Enter/Mellomrom) og dra-og-slipp. Etter opplasting vises utlest tekst i tekstområdet før «Analyser» (FR-2). Mislykket opplasting beholder det studenten allerede har skrevet. |
| `{components.button-primary}` | «Analyser», «Endre CV og analyser på nytt», «Lag forslag» | Én per skjerm. Deaktiveres ikke stille: trykk på tomt skjema viser feilen (FR-1). Under kjøring vises «Analyserer…» og knappen kan ikke trykkes to ganger. |
| `{components.ring-score}` | Resultat | Ikke interaktiv. Tekstalternativ «Score 58 av 100». Uten nøkkelord vises ring ikke (FR-6). |
| `{components.stat-tile-hit}` m.fl. | Resultat | Ikke interaktive i v1. Rekkefølge alltid Treff, Delvis treff, Ikke funnet. |
| `{components.classification-card}` | Resultat | Sammenleggbar (`details/summary`). Alle åpne som standard; grupper med 0 nøkkelord vises ikke. Åpen/lukket huskes ikke mellom analyser. |
| `{components.keyword-item}` med `{components.quote}` | Resultat | Treff og Delvis treff viser sitatet (FR-7), Delvis treff i tillegg synonymet. Ikke funnet viser teksten «Verken nøkkelordet eller noe synonym står i CV-en». Sitat med lang tekst bryter linjer, aldri rulling sideveis. |
| `{components.pill-ki}` / `{components.pill-kode}` | Resultat, Forbedre | Ikke-interaktive merker med tekstalternativ («Laget av språkmodellen (KI)», «Regnet ut av vanlig kode»). Plasseres der opphavet er relevant (se skissen). Forklaringen ligger på «Slik regnes scoren», ikke på resultatsiden. |
| Gapanalyse-kort | Resultat | Nummerert liste av Ikke funnet-nøkkelord med annonseutdrag. «Kopier gapanalysen» (FR-16). Uten gap: `{components.state-card-success}`. |
| Skrivemodusvalg | Forbedre | Todelt valg (radiogruppe): Foreslå (forhåndsvalgt) og Skriv om, med én setning om hva hver gir. Kan byttes før hver generering (FR-11). |
| Forslagskort | Forbedre | Nøkkelord-merke, sitat med uthevet treff, råd; for Ikke funnet et spørsmål, aldri tekst. Råd med tekst har «Kopier» (FR-16); spørsmål om det som ikke er funnet har ingen «Kopier», siden det ikke er noe å kopiere. |
| Før/etter-kort | Forbedre (Skriv om) | Original sitat ved siden av omskrevet tekst (stablet på mobil). «Kopier» kopierer bare den omskrevne teksten. |
| Brevdisposisjon / søknadsbrevutkast | Forbedre | Foreslå gir brevdisposisjon, Skriv om gir søknadsbrevutkast (FR-14). Avsnitt viser sitatene det bygger på. Setninger som nevner Ikke funnet-nøkkelord markeres med ikon og tekst (FR-14). Én «Kopier»-knapp for hele; kopiert tekst har ingen markeringer (FR-16). |
| `{components.demo-banner}` | Alle skjermer i demomodus | Alltid synlig, ikke avvisbar. |
| `{components.state-card}` | Ny score, ingen gap, feil | Se State Patterns. |
| Bekreftelsesdialog | Sletting | Modal, én nivå dyp. Fokus på «Avbryt» ved åpning. Esc lukker som «Avbryt». |
| Meny-panel | Toppfelt, «Meny» | Panel under toppfeltet. Innhold: «Slik regnes scoren», gruppen «Utseende» (radiogruppe: Følg enheten, Lys, Mørk, valget huskes i nettleseren) og «Logg inn» eller «Logg ut». Åpnes og lukkes med Enter/Mellomrom, Esc lukker og gir fokus tilbake til «Meny». Fanger ikke fokus. |
| Markert setning (FR-14) | Forbedre (utkast) | Setning som nevner et nøkkelord som ikke er funnet, vises med ⚠, tekst fra Voice and Tone («Denne setningen nevner …») og `{colors.partial}`-flate. Studenten må ta stilling; teksten kopieres uten markering (FR-16). |
| Navn-ved-lagring | «Lagre» på Resultat/Forbedre, innlogget | Liten dialog med navnefelt (forhåndsutfylt med stillingstittel) og «Lagre» (FR-19, FR-20). |
| Historikkrad | Historikk | Dato, navn, score (tall + ring-liten er ikke nødvendig); handlinger «Åpne» og «Analyser lagret CV mot ny annonse». |
| Tilbakevendende gap | Historikk | Liste «SQL: Ikke funnet i 3 av 5 analyser», størst først, vises fra to analyser (FR-21). |

## State Patterns

| Tilstand | Skjerm | Behandling |
|---|---|---|
| Tom | Analyse | Tomme felt med synlige etiketter og én-linjes hjelp. «Analyser» er trykkbar og gir feil ved tomt felt (FR-1). |
| Tom | Historikk | «Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»». Lenke til Analyse. Samme mønster på Mine data. |
| Tom | Tilbakevendende gap | «Gap som går igjen vises her når du har lagret to analyser.» |
| Lasting med fremdrift | Analyse → Resultat | Trinnvis tekst i `{components.state-card}`: «Leser CV-en», «Henter nøkkelord fra annonsen» (✦ KI-merke), «Regner ut score» (Kode-merke). Egen hjelpetekst om at det kan ta opptil 15 sekunder i normal modus (NFR-4); i demomodus vises ingen ventetid. Fokus og skjermleser-melding flyttes til resultatoverskriften når den er klar (`aria-live="polite"`). |
| Lasting med fremdrift | Forbedre | Samme mønster, «Lager forslag», og tekst vises ikke før sitatkontrollen er ferdig (NFR-4, FR-15). |
| Feil, med mulighet for nytt forsøk | Alle | `{components.state-card-error}` med ✕, forklaring i Voice and Tone og én handling («Prøv igjen» eller «Lim inn som tekst»). Inndata beholdes alltid. Aldri halvferdig score (NFR-2). |
| Feil i skjema | Analyse, Registrer | Feil under feltet, oppsummering øverst for flere feil, fokus til første feil. |
| Suksess: ny score | Resultat etter ny analyse | `{components.state-card}` med «Forrige analyse 58 → Ny analyse 65, ↑ 7 poeng», samme annonse og samme nøkkelord, og hvilket nøkkelord som endret status (FR-10). |
| Suksess: ingen gap | Resultat | `{components.state-card-success}`: «✓ Ingen gap. Alle nøkkelordene fra stillingsannonsen er funnet i CV-en» (FR-8). |
| Demomodus | Alle | Banner øverst. Analyse viser testparvalg (Demo-skjerm) i stedet for frie felt. CV kan redigeres og analyseres på nytt (FR-10, FR-26); Forbedre er bare tilgjengelig for uendret CV, ellers vises forklaring og lenke «Bruk opprinnelig CV». |
| Grense nådd | Analyse, Forbedre | Beskjed fra Voice and Tone; handlingsknapp deaktiveres med forklaring (ikke bare grå), ingen kall gjøres (NFR-12). |
| Ingen gap | Resultat | Se «Suksess: ingen gap»; gapkortet byttes ut. |
| Økt utløpt | Resultat | Resultatet er borte etter økten (FR-10); startskjermen vises uten feilmelding. |
| Ikke funnet / ikke ditt | Historikk, Mine data | Forespørsel etter en annens analyse (FR-24) vises som «Fant ikke dette.», uten å avsløre om den finnes. |
| Lagring | Resultat/Forbedre innlogget | Etter «Lagre»: «Lagret som «Trainee økonomi»» i 3 sekunder. |

## Interaction Primitives

- **Tastatur.** Alt kan brukes uten mus (NFR-10). Tab-rekkefølge følger lesing. Sammendrag i grupper åpnes med Enter/Mellomrom. Fanelinjen er en liste av lenker (ikke ARIA-faner siden de bytter side).
- **Fokus.** Synlig 3 px fokusring (`{colors.accent}`) på alt. Ved sidebytte flyttes fokus til sidens `h1`. Ved dialog fanges fokus og gis tilbake til utløseren ved lukking.
- **Kopiering.** «Kopier»-knapper (FR-16) skriver ren tekst til utklippstavlen, uten sitathenvisninger og markeringer. Etikett blir «Kopiert» i 2 sekunder og annonseres (`aria-live`). Ingen nedlasting (§9.2).
- **Sammenleggbare grupper.** Alle åpne som standard; kan lukkes enkeltvis. Hele raden i sammendraget er trykkflate (min 44 px). Bruker `details/summary`, så virker uten skript.
- **Endre og analysere på nytt (FR-10).** Fra Resultat bringer «Endre CV og analyser på nytt» studenten til Analyse med CV-teksten forhåndsutfylt og annonsen beholdt. Nøkkelordene fra forrige analyse gjenbrukes så lenge annonsen er uendret i økten, og skjermen sier det («Samme nøkkelord som sist»). Endres annonsen, hentes nye nøkkelord, og skjermen sier det. Etter analysen vises delta mot forrige score.
- **Skrivemodus.** Valget gjøres før hver generering; forhåndsvalg er Foreslå (FR-11).
- **Rulling.** Bare vertikal. Resultatsiden er én lang side, ingen faner på resultatinnholdet.
- **Forbudt:** automatisk innsending, autoavspilling, popup som avbryter lesing, tidsbegrensede meldinger for feil, nedlasting av filer.

## Accessibility Floor

Oppførsel. Visuell kontrast (alle par er regnet ut) står i DESIGN.md, Colors.

- Alt kan brukes med tastatur (NFR-10). Skip-lenke «Hopp til innhold».
- Brødtekst minst 4,5:1; UI-komponenter og kanter minst 3:1 (DESIGN.md, Colors: kontrastfunn og rettelse til `line-strong`).
- Status er aldri bare farge: ikon + tekst for Treff, Delvis treff, Ikke funnet; KI skilles fra Kode på kantstil (stiplet/heldekkende) og tekst.
- Skjermleser: ringen har tekstalternativ; statusmerker leses som tekst («Treff»); pillene leses «Laget av språkmodellen (KI)» / «Regnet ut av vanlig kode»; sitatets uthevede ord er `<mark>` slik at det kan annonseres; gruppene er `details/summary` med antall i tittelen.
- Overskriftsstruktur: én `h1` per skjerm, `h2` for grupper og gapanalyse.
- Dynamiske meldinger (feil, kopiert, resultat klart) i `aria-live`; feil kobles til feltet med `aria-describedby`.
- Språk: `lang` settes på engelske nøkkelord, sitater og tekst.
- Trykkflater minst 44 × 44 px. 200 % zoom uten tap av innhold; ingen horisontal rulling ved 375 px (NFR-9).
- Redusert bevegelse: ingen animasjoner annet enn pilvending; respekterer `prefers-reduced-motion`.
- Mørk modus følger enheten og holder samme kontrast.
- Ingen full WCAG-revisjon i v1 (NFR-10).

## Key Flows

### UJ-1. Ingrid finner ut hvorfor CV-en ikke treffer (Analyse, Resultat, Slik regnes scoren)

1. Ingrid åpner appen på mobilen. **Analyse** vises uten innlogging.
2. Hun limer inn stillingsannonsen «Trainee økonomi og regnskap, Nordvik Handel AS» (FR-1).
3. Hun laster opp CV-en som PDF; den utleste teksten vises i CV-feltet, og hun leser gjennom den (FR-2).
4. Hun trykker «Analyser». Fremdriftskortet viser tre trinn (FR-3, FR-4).
5. **Resultat** vises: ring 58, tre fliser (7, 1, 5) og nøkkelord gruppert etter status (FR-5, FR-6, FR-7).
6. **Klimaks:** i gruppen «Ikke funnet» ser Ingrid «budsjettering» og skjønner hva som mangler, mens hun i Treff-gruppen ser setningen fra CV-en som ga hvert treff.
7. Hun trykker «Slik regnes scoren» for å se regelen (FR-9) og går tilbake.
8. Hun trykker «Endre CV og analyser på nytt», legger til budsjettarbeidet fra linjeforeningen og analyserer på nytt mot de samme nøkkelordene (FR-10).
9. Resultatsiden viser 58 → 65, ↑ 7 poeng, og «budsjettering» er nå Treff.

Kanttilfelle: skannet PDF gir «Fant ingen tekst i PDF-en…» på Analyse; hun limer inn teksten (FR-2).

### UJ-2. Jonas analyserer en engelsk annonse (Analyse, Resultat)

1. Jonas limer inn en engelsk stillingsannonse og sin norske CV på **Analyse**.
2. Han trykker «Analyser». Språkkontrollen stopper før noe sendes (FR-3).
3. **Klimaks:** meldingen «CV-en er på norsk, og annonsen er på engelsk. Seksti-sju sammenligner bare tekster på samme språk…» står rett over feltene, og begge tekstene er beholdt.
4. Han limer inn den engelske CV-en.
5. Analysen kjører; nøkkelord og sitater står på engelsk, resten av grensesnittet på norsk (NFR-8).

### UJ-3. Ingrid forbedrer CV-en og skriver søknadsbrev (Resultat, Forbedre)

1. På **Resultat** trykker Ingrid «Forbedre CV og brev».
2. **Forbedre** viser skrivemodusene; Foreslå er forhåndsvalgt (FR-11).
3. Første gang ser hun informasjonen om at CV-en og annonsen sendes til språkmodellen, og trykker «Forstått, lag forslag» (FR-11).
4. Hun får forbedringsforslag, hvert med nøkkelord og sitat. For «Power BI» står spørsmålet «Har du erfaring med Power BI? Legg det i så fall til selv» (FR-12).
5. Hun bytter til Skriv om og lager på nytt. Hun ser to omskrevne tekster med originalsitat ved siden av (FR-13).
6. Hun åpner søknadsbrevutkastet; hvert avsnitt viser sitatene det bygger på (FR-14).
7. **Klimaks:** en setning om SQL er markert fordi «SQL» ikke står i CV-en, og Ingrid må ta stilling til den.
8. Hun trykker «Kopier» på forslag og brev og redigerer videre i sitt eget dokument (FR-16).

### UJ-4. Ingrid følger søknadene over tid (Registrer, Resultat, Historikk, Mine data)

1. Ingrid trykker «Logg inn» og velger «Opprett konto». Siden viser «Dette lagrer vi» (FR-17).
2. Hun krysser av «Jeg har lest dette og samtykker» og oppretter kontoen.
3. Etter en analyse trykker hun «Lagre», gir analysen navnet «Trainee økonomi» og lagrer (FR-19, FR-20).
4. Over noen uker starter hun nye analyser fra **Historikk** med den lagrede CV-en, uten å laste den opp på nytt (FR-20).
5. **Klimaks:** i Historikk står «SQL: Ikke funnet i 3 av 5 analyser» (FR-21).
6. Senere åpner hun **Mine data** og ser alt som er lagret (FR-22).
7. Etter at hun har fått jobb, velger hun «Slett konto», bekrefter, og kontoen og alt innhold er borte (FR-23).

### UJ-5. Sensoren kjører appen uten gruppens nøkler (Demo, Resultat, Forbedre, Historikk)

1. Kari starter appen i demomodus etter README. Bannerets tekst «Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.» står øverst (FR-25, FR-28).
2. På **Demo** velger hun ett av de fem testparene (FR-26).
3. **Resultat** vises på under to sekunder med de samme tallene hver gang.
4. Hun prøver begge skrivemodusene på **Forbedre**; informasjonen sier at ingenting sendes (FR-11, FR-26).
5. Hun endrer CV-en og analyserer på nytt; Forbedre er nå låst med forklaring (FR-26).
6. **Klimaks:** hun logger inn med demokontoen fra README og ser en ferdig utfylt historikk (FR-27).

## Skisse av resultatsiden

Skisse (lav detaljgrad) av resultatsiden i trinn 1, etter at Ingrid har analysert. Visuell referanse med ekte farger, lys og mørk: [mockups/direction-myke-kort.html](mockups/direction-myke-kort.html). Skissen og tabellene i spinene vinner over mocken. KI-merking på resultatsiden er bare de to pillene; ingen forklaringsboks.

### Desktop (700 px og over)

```
+--------------------------------------------------------------------------+
| [Demobanner, bare i demomodus]                                           |
+--------------------------------------------------------------------------+
| Seksti-sju     Analyse  Historikk  Mine data  Slik regnes scoren   Meny  |
+--------------------------------------------------------------------------+
|  Slik treffer CV-en din annonsen                                         |
|  Trainee økonomi og regnskap, Nordvik Handel AS                          |
|                                                                          |
|  +----------------+  +------------------------------------------------+  |
|  |     .----.     |  |  [  7  ]        [  1  ]         [  5  ]        |  |
|  |    ( 58   )    |  |  ✓ Treff      ◐ Delvis treff   ✕ Ikke funnet   |  |
|  |     '----'     |  |  [Kode]                                        |  |
|  |    av 100      |  |                                                |  |
|  |    [Kode]      |  |                                                |  |
|  +----------------+  +------------------------------------------------+  |
|                                                                          |
|  Nøkkelord fra annonsen  [✦ KI]                                          |
|  +--------------------------------------------------------------------+  |
|  | (✓) Treff · 7                                                    v |  |
|  |  +-------------------------+  +----------------------------------+ |  |
|  |  | ✓ Treff                 |  | ✓ Treff                          | |  |
|  |  | regnskap                |  | dataanalyse                      | |  |
|  |  | «...grunnleggende       |  | «...statistikk og                | |  |
|  |  |   __regnskap__, ...»    |  |   __dataanalyse__»               | |  |
|  |  +-------------------------+  +----------------------------------+ |  |
|  |   ... (to kolonner)                                                |  |
|  +--------------------------------------------------------------------+  |
|  | (◐) Delvis treff · 1                                             v |  |
|  |  Microsoft Excel «__Excel__ (formler, ...)». Synonym: «Excel»      |  |
|  +--------------------------------------------------------------------+  |
|  | (✕) Ikke funnet · 5                                              v |  |
|  |  budsjettering  økonomistyring  fakturering  Power BI  SQL         |  |
|  +--------------------------------------------------------------------+  |
|                                                                          |
|  Gapanalyse: dette mangler i CV-en                    [Kopier]           |
|   1. budsjettering   Annonsen: «Hjelpe til med budsjettering...»         |
|   2. økonomistyring  ...                                                 |
|                                                                          |
|  [ Endre CV og analyser på nytt ]  [ Forbedre CV og brev ]               |
|  Slik regnes scoren                                       [ Lagre ]      |
+--------------------------------------------------------------------------+
```

### Mobil (375 px)

```
+-----------------------------+
| [Demobanner i demomodus]    |
| Seksti-sju    [Analyse] Meny|
+-----------------------------+
| Slik treffer CV-en din      |
| annonsen                    |
| Trainee økonomi og          |
| regnskap, Nordvik Handel AS |
|                             |
| +-------------------------+ |
| |          .----.         | |
| |         ( 58   )        | |
| |          '----'         | |
| |         av 100 [Kode]   | |
| +-------------------------+ |
| +-------------------------+ |
| | [7]      [1]      [5]   | |
| | ✓Treff ◐Delvis ✕Ikke fu.| |
| +-------------------------+ |
|                             |
| Nøkkelord  [✦ KI]           |
| +-------------------------+ |
| | (✓) Treff · 7         v | |
| |  ✓ Treff                | |
| |  regnskap               | |
| |  «...grunnleggende      | |
| |   __regnskap__, ...»    | |
| |  (ett kort per rad)     | |
| +-------------------------+ |
| | (◐) Delvis treff · 1  v | |
| +-------------------------+ |
| | (✕) Ikke funnet · 5   v | |
| +-------------------------+ |
|                             |
| Gapanalyse        [Kopier]  |
|  1. budsjettering           |
|  ...                        |
|                             |
| [Endre CV og analyser ...]  |
| [Forbedre CV og brev]       |
| Slik regnes scoren          |
|                             |
+-----------------------------+
| Analyse | Historikk | Mine  |   (fanelinje; utlogget: Analyse | Logg inn)
+-----------------------------+
```

Flisetikettene på 375 px skal ikke avkortes; «Ikke funnet» kan brytes til to linjer. Tre fliser forblir i rad (se DESIGN.md, Components).

## Surface closure

| FR | Flate |
|---|---|
| FR-1, FR-2, FR-3 | Analyse |
| FR-4, FR-5, FR-6, FR-7, FR-8 | Resultat |
| FR-9 | Slik regnes scoren |
| FR-10 | Resultat (knapp) og Analyse (forhåndsutfylt) |
| FR-11 til FR-16 | Forbedre |
| FR-17, FR-18 | Registrer / logg inn; «Logg ut» i Meny |
| FR-19 | «Lagre»-knapp på Resultat og Forbedre med navnedialog |
| FR-20, FR-21 | Historikk |
| FR-22, FR-23 | Mine data |
| FR-25, FR-26 | Demo og banner |
| FR-27 | Registrer / logg inn (innlogging med demokonto, detaljer i README) og Historikk |
| **FR-24** | **Ingen skjerm.** Tilgangskontroll i tjeneren; synlig bare som tilstanden «Fant ikke dette» |
| **FR-28** | **Ingen skjerm.** `.env.example` og README, utenfor appens grensesnitt |

## Mockups

Spinene vinner over mockupene ved konflikt. Mockupene illustrerer og er ikke oppdatert når spinene er endret.

- [Resultatsiden, fire retninger (valgt: Myke kort)](mockups/direction-myke-kort.html) — Information Architecture, Component Patterns, «Skisse av resultatsiden». Forklaringsboksene for KI/Kode i mocken er fjernet i spinen.
- [Forbedre](mockups/key-forbedre.html) — Component Patterns (Skrivemodusvalg, Forslagskort, Før/etter-kort, Brevdisposisjon), UJ-3. Kopier-knappen på spørsmålskort i mocken er fjernet i spinen.
- [Mobilnavigasjon](mockups/key-mobil-navigasjon.html) — Navigasjon, Meny-panel, demobanner, tom Historikk.
- [Analyse (inndata)](mockups/key-analyse-inndata.html) — FR-1 til FR-3, feil i skjema, skannet PDF.

## Åpne punkter

Alle antakelser fra første utkast ble godkjent av gruppen 2026-11-25 (faner, tema-bryter, flyt fra Resultat til Forbedre, FR-11 med ett klikk, demo-liste og meldingstekster). Det som gjenstår:

1. Demo-skjerm: antatt liste med fem kort (fagfelt, annonsetittel, språk); er ikke mocket. Navnene settes av gruppen fra testsettet.
2. Historikk, Mine data, Registrer / logg inn og Demo er ikke mocket (spine-only).
3. Ringens segmentskille på 2 px er en presisering som ikke finnes i mocken (DESIGN.md, Colors).
4. FR-24 og FR-28 har ingen skjerm (se Surface closure).
5. Trinn 2 på mobil: før/etter-kort stables; vist i mocken, men ikke testet med ekte brukere.
