# Story 2.2: Spille inn ekte svar for testsettet

## 2026-12-03 kl. 01:44 — Edgar Mork

### Oppgave
Implementere story 2.2 etter spesifikasjonen `.docs/implementation-artifacts/spec-2-2-spille-inn-ekte-svar-for-testsettet.md`: et innspillingsskript, ekte nøkkelordsvar fra Claude for de fem testparene, SM-1-kontroll, KONTROLL.md og tester som ikke lenger forutsetter håndskrevne svar. Ikke commit.

### Plan
- Skrive `backend/scripts/spill_inn.py` og `backend/tests/test_spill_inn.py` (falsk klient, ingen nett).
- Kjøre innspillingen én gang i normal modus (`DEMO_MODE=false`), med færrest mulig kall.
- Kjøre SM-1, utvide testen med falske gap etter SM-C1, skrive KONTROLL.md og oppdatere backend- og e2e-tester.

### Resultat
- Nytt: `backend/scripts/spill_inn.py` (`--bare <id>`, ett nytt forsøk ved `UGYLDIG_SVAR`, stopper på andre feil og viser bare feilkoden og unntaksklassen/HTTP-status, aldri nøkkel eller SDK-tekst), `backend/tests/test_spill_inn.py` (10 tester), `backend/tests/innspilt.py` (felles sjekker mot innspilte svar).
- Promptversjon 2 feilet: 01-okonomi ga to ganger «Bachelor i økonomi og administrasjon» (5 ord), som brøt formen. Promptmalen fikk en regel om utdanningskrav og ordtelling, og `PROMPT_VERSJON` ble økt til «3». Mappen `ferdiginnspilt/2` (håndskrevne svar) er slettet.
- Innspilt med versjon 3: 01 15 nøkkelord, 1,6 s; 02 14, 2,8 s; 03 15, 1,4 s (2 forsøk); 04 12, 2,0 s; 05 15, 1,6 s (2 forsøk). Totalt 12 API-kall (4 på v2 inkl. 2 diagnosekall, 7 på v3, 1 ny innspilling av 04).
- SM-1: 5/5 gap for 01, 02, 03, 05 og 4/5 for 04; 0 falske gap etter SM-C1 for alle. Dokumentert i `.docs/testdata/ferdiginnspilt/3/KONTROLL.md`.
- 04-ingenior er ikke godkjent ved manuell kontroll: Claude ga norske nøkkelord for den engelske annonsen (Risikovurdering, Problemløsning, Engelsk, Bachelor/Master i maskinteknikk), så det blir reelt fire falske gap. Ny test `test_nokkelordene_star_i_annonsen` er merket `xfail(strict=True)` for 04.
- Testene er oppdatert til de ekte svarene (score, antall og gap leses fra analysen): `test_analyse_service`, `test_analyse_rute`, `test_demo_klient`, `test_testsett` (foreldreløs-test godtar KONTROLL.md og bare gjeldende versjonsmappe), `test_testsett_fasit`, `test_anthropic_klient`, og e2e `demoflyt`, `oppstart`, `resultat`. README har én ny linje i avsnittet om normal modus.
- Verifisert: `uv run pytest` 356 passed, 1 xfailed; `npm run typecheck`, `npm test` (78), `npx playwright test` (55 passed), eslint på e2e uten feil. Ukommittert.

### Åpne punkter
- 04-ingenior: promptversjon 3 gir norske nøkkelord for den engelske annonsen (brudd på FR-4 og reelt SM-C1). Lag promptversjon 4 (oppgi annonsens språk i brukermeldingen, eller skriv systemprompten på engelsk) og spill inn på nytt (ca. 5 kall); fjern da xfail-markeringen.
- 03-sykepleie og 05-laerer ga `UGYLDIG_SVAR` på første forsøk med v3. Årsaken er ikke logget; formen bør sjekkes ved neste innspilling.

## 2026-12-03 kl. 01:48 — Edgar Mork

### Oppgave
Koordinatoren godkjente promptversjon 4 for å rette språkfeilen i 04-ingenior: annonsens språk avgjøres i kode og står i brukermeldingen. Alle fem par skulle spilles inn på nytt, med budsjett på 5 kall pluss ett nytt forsøk per par.

### Plan
- `AnthropicKlient.hent_nokkelord` kaller `core.sprak.avgjor_sprak`, og `lag_brukermelding(annonse, sprak)` får en språklinje. Systemprompten får en regel om å aldri oversette. `PROMPT_VERSJON` blir «4».
- Ny innspilling, KONTROLL.md, fjerne xfail og kjøre testene.

### Resultat
- Kode og tester er endret: `prompter/nokkelord.py` (`SPRAKLINJE`, regel i systemprompten), `prompter/__init__.py` («4»), `anthropic_klient.py`, `test_anthropic_klient.py` (nye tester for språklinjen) og `test_testsett_fasit.py` (xfail er fjernet).
- 8 kall. 02, 03, 04 og 05 er spilt inn i `ferdiginnspilt/4/`: alle har 5/5 gap og 0 falske gap, og alle nøkkelordene står i annonsen. 04 er rettet og har engelske nøkkelord.
- **01-okonomi ga UGYLDIG_SVAR to ganger** (svar uten forventet form, sannsynligvis et gradsnavn på fem ord). Det er ikke prøvd mer, fordi budsjettet var brukt opp. `ferdiginnspilt/3/` er beholdt fordi versjon 4 er ufullstendig. Backend-testene er røde (36 feiler, alle fordi svaret for 01 mangler). e2e er ikke kjørt.

### Åpne punkter
- 01-okonomi mangler svar for promptversjon 4. Det krever en beslutning: én promptjustering til (versjon 5, for eksempel en tydeligere regel om at grenser på 3 ord går foran «samme ord som i annonsen») og ny innspilling, eller tilbake til versjon 3.

## 2026-12-03 kl. 01:49 — Edgar Mork

### Oppgave
Koordinatoren valgte promptversjon 5: lengdegrensen på tre ord skal gå foran annonsens ordlyd (med gradseksemplet), språklinjen beholdes. Alle fem par skulle spilles inn på nytt, mappene 3 og 4 slettes og testene være grønne. Stopp hvis et par feiler etter nytt forsøk.

### Plan
- Ny regel i systemprompten, `PROMPT_VERSJON` blir «5», og innspillingen kjøres med en lokal SDK-innpakning som viser hvorfor et svar ble avvist.

### Resultat
- 5 kall. 01 er spilt inn (andre forsøk), og 02 er spilt inn. **03-sykepleie ble avvist to ganger med 18 og 16 nøkkelord** (grensen er 15), ingen var for lange. Innspillingen stoppet, og 04 og 05 ble ikke prøvd. 01 ble også avvist i første forsøk med 16 nøkkelord.
- 01 på versjon 5 har reelt to falske gap: «daglig regnskap» og «bachelorgrad», der eksemplet i promptmalen ble tatt bokstavelig og ordet ikke står i annonsen.
- Mappene 3 og 4 er beholdt (versjon 5 er ufullstendig). Backend-testene er røde, og e2e er ikke kjørt. Detaljer står i `ferdiginnspilt/5/KONTROLL.md`.

### Åpne punkter
- Promptversjon 5 er ufullstendig: 03 gir over 15 nøkkelord, og 01 får falske gap av gradseksemplet. Det trengs en beslutning om versjon 6 eller tilbake til en tidligere versjon. Backend-testene er røde til da.

## 2026-12-03 kl. 01:54 — Edgar Mork

### Oppgave
Koordinatoren valgte promptversjon 6, bygd på versjon 4: språklinjen og regelen om å aldri oversette beholdes. Nytt er «Gi aldri flere enn 15 nøkkelord …», en lengderegel med et nøytralt eksempel og eventuelt `max_length=15` på `NokkelordSvar`. Skriptet skal vise hvorfor et svar ble avvist. Mappene 3–5 skal slettes, KONTROLL.md oppdateres med manuell vurdering av falske gap, og testene skal være grønne.

### Plan
- Endre promptmalen og øke `PROMPT_VERSJON` til «6». Legge til `max_length=15` etter å ha sjekket mot falsk transport at SDK-et godtar det (det legger `{maxItems: 15}` i skjemabeskrivelsen og validerer selv; JSON-formen er uendret).
- `AnthropicKlient(ved_avvist_svar=...)` får nøkkelordlisten fra avviste svar; `spill_inn.meld_avvist_svar` skriver antall og for lange nøkkelord.
- Spille inn, slette mappene 3–5, skrive KONTROLL.md og kjøre alle testene.

### Resultat
- 5 kall, alle godkjent i første forsøk. Alle par har 15 nøkkelord, 5/5 gap, 0 falske gap målt og høyst 1 reelt (04: «written English»; 02: «version control» er et grensetilfelle). Svartid 1,2–1,6 s. Score: 01 57, 02 57, 03 37, 04 50, 05 67.
- `ferdiginnspilt/6/` har 5 svar og `KONTROLL.md`. Mappene 3, 4 og 5 er slettet.
- `uv run pytest`: 365 passed. `npm run typecheck` er ok, `npm test` 78 passed og `npm run e2e` 55 passed. Ukommittert.
- API-kall i hele storyen: 30 (12 + 8 + 5 + 5).

### Åpne punkter
- 03-sykepleie får score 37 mot 54 i fasiten, fordi Claude tar med flere ekte krav fra annonsen (infusjon, prosedyrer, hygiene, autorisasjon). Vurder om fasiten eller annonsen i testparet bør justeres.
