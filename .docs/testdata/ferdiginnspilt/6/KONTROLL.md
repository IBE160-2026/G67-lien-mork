# Kontroll av innspilte nøkkelordsvar – promptversjon 6

Manuell kontroll etter PRD §7 (story 2.2). Svarene er spilt inn med `backend/scripts/spill_inn.py`.

| | |
|---|---|
| Dato | 2026-12-03 |
| Modell | `claude-haiku-5-5` |
| Innsats / `max_tokens` | `low` / 4 000 |
| Promptversjon | 6 (`adapters/sprakmodell/prompter/nokkelord.py`) |
| Kall | 5, alle godkjent i første forsøk |

## Promptmalen

Versjon 6 bygger på versjon 4:

- Annonsens språk avgjøres i kode (`core.sprak.avgjor_sprak`) og står i brukermeldingen, for
  eksempel «Annonsen er på engelsk. Skriv nøkkelordene og stillingstittelen på engelsk, slik de
  står i annonsen.» Systemprompten sier at nøkkelordene skrives på annonsens språk, helst med
  annonsens ord, og aldri oversettes.
- «Gi aldri flere enn 15 nøkkelord. Har annonsen flere krav, velger du de 15 viktigste.»
- «Hvert nøkkelord er høyst tre ord. Er et krav lengre i annonsen, bruker du kjernen av det med
  annonsens egne ord (for eksempel «Master i fornybar energi og miljøteknologi» → «fornybar
  energi»).» Eksemplet er bevisst ikke hentet fra testsettet.
- `NokkelordSvar.nokkelord` har `max_length=15`. SDK-et sender grensen som et hint i skjemaet
  (`"description": "{maxItems: 15}"`) og sjekker den når svaret tolkes. JSON-formen på svarene er
  uendret.

Historikk: versjon 2 ga et gradsnavn på fem ord (01). Versjon 3 ga norske nøkkelord for den
engelske annonsen i 04. Versjon 4 ga et gradsnavn på fem ord igjen (01). Versjon 5 ga 16–18
nøkkelord (01, 03) og kopierte eksemplet «bachelorgrad». Mappene for versjon 2–5 er slettet, og
funnene står i sesjonsloggen.

## Oppsummering

SM-1 og SM-C1 er målt med `samme_nokkelord(..., med_synonymer=True)`. «Falske gap, reelt» er
vurdert for hånd: gap der CV-en har kravet, men ikke med ordene i nøkkelordet.

| Testpar | Nøkkelord | Gap funnet | Falske gap (SM-C1), målt | Falske gap, reelt | Andre gap | Score (fasit) | Svartid |
|---|---|---|---|---|---|---|---|
| 01-okonomi | 15 | 5/5 | 0 | 0 | 1 | 57 (58) | 1,6 s |
| 02-informatikk | 15 | 5/5 | 0 | 1 | 1 | 57 (54) | 1,2 s |
| 03-sykepleie | 15 | 5/5 | 0 | 0 | 4 | 37 (54) | 1,2 s |
| 04-ingenior | 15 | 5/5 | 0 | 1 | 2 | 50 (45) | 1,2 s |
| 05-laerer | 15 | 5/5 | 0 | 0 | 0 | 67 (60) | 1,2 s |

Alle svartider er godt under målet på 15 s. Alle nøkkelordene står i annonsen og er på annonsens
språk, noe `test_nokkelordene_star_i_annonsen` sjekker.

**Resultat:** SM-1 holder for alle fem testparene, og SM-C1 (høyst ett falskt gap) holder også ved
manuell kontroll.

## Per testpar

### 01-okonomi (norsk)

Regnskap, Avstemminger, Fakturering, Budsjettering, Økonomistyring, Dataanalyse, Power BI,
Presentasjon, Bachelor i økonomi, Microsoft Excel, SQL, Samarbeid, Kundeservice, Norsk, Engelsk.

- Alle 13 nøkkelordene i fasiten er med, pluss «Avstemminger» og «Bachelor i økonomi» (Treff).
- Andre gap: «Avstemminger» («Daglig regnskap og avstemminger»). Ordet står ikke i CV-en, så det er
  et ekte gap.
- Ingen falske gap.

### 02-informatikk (engelsk)

JavaScript, TypeScript, React, REST API, Python, unit testing, Docker, CI/CD, PostgreSQL, Agile,
Git, version control, teamwork, computer science, English.

- Alle 12 nøkkelordene i fasiten er med, pluss «computer science» og «English» (Treff) og
  «version control».
- Andre gap: «version control» (annonsen: «Familiar with Git and version control»). CV-en har
  ikke ordene «version control», men den viser Git i bruk («Used Git and pull requests in a team
  of five», «Git and GitHub»), og Git er versjonskontroll. **Vurdering: CV-en dekker kravet, så
  dette er ett falskt gap.** Git er alt et eget nøkkelord med Treff. Det er innenfor SM-C1
  (høyst ett).

### 03-sykepleie (norsk)

Sykepleie, Pasientobservasjon, Legemiddelhåndtering, Intravenøs behandling, Infusjon, Sårstell,
Prosedyrer, Pårørende, Smittevern, Hygiene, Dips, Autorisasjon, HLR, Førstehjelp, Teamarbeid.

- «kommunikasjon» og «turnus» (Treff i fasiten) står ikke blant de innspilte nøkkelordene, så de er
  verken Treff eller gap i analysen. Nye med Treff: «Sykepleie» og «Pårørende».
- Andre gap: «Infusjon», «Prosedyrer», «Hygiene» og «Autorisasjon». Alle er krav i annonsen
  («oppfølging av infusjoner», «enkle prosedyrer», «god hygiene», «godkjent norsk autorisasjon er
  en fordel»), og ingen av ordene står i CV-en, så de er ekte gap.
- Ingen falske gap. Scoren (37) er lavere enn i fasiten (54), fordi annonsen har flere konkrete krav
  enn fasiten tok med.

### 04-ingenior (engelsk)

SolidWorks, FEA, ANSYS, MATLAB, risk assessment, ISO 9001, Six Sigma, Python, 3D models, problem
solving, MSc, BSc, mechanical engineering, written English, report writing.

- Alle 10 nøkkelordene i fasiten er med, og alle er på engelsk. Språkfeilen fra versjon 3 er borte.
- Andre gap: «3D models» («Create 3D models and drawings in SolidWorks»; CV-en nevner SolidWorks,
  men ikke 3D-modeller), som er et ekte gap. «written English» («Good written English») er et
  **falskt gap**: CV-en har «English (fluent)», men Treff-regelen krever hele uttrykket. Det er
  ett falskt gap, innenfor SM-C1.

### 05-laerer (norsk)

Klasseledelse, Læreplan, Fagfornyelsen, Matematikk, Norsk, Tilpasset opplæring, Inkludering,
Spesialpedagogikk, Lese- og skrivevansker, Vurdering, Foreldresamarbeid, Digitale verktøy,
Relasjonskompetanse, Samarbeid, Grunnskolelærerutdanning.

- Mangler fra fasiten: «PPT», «SFO» (Delvis treff) og «elevsamtale» (Treff). Nye med Treff:
  «Norsk», «Samarbeid» og «Grunnskolelærerutdanning».
- Gapene er nøyaktig de fem i fasiten. Ingen falske gap.

## Foreslå (`generer`, story 3.2)

Spilt inn med `spill_inn.py --trinn2 foresla` 2026-12-03: `claude-haiku-5-5`, innsats `low`,
`max_tokens` 16 000, promptmal `adapters/sprakmodell/prompter/foresla.py`. Nøkkelordene er
klassifisert med analyseløpet på de innspilte nøkkelordsvarene over. Svarene er nøklet med
`fingeravtrykk("generer", "6", "foresla", annonse, cv)`; `PROMPT_VERSJON` er ikke økt, siden
nøkkelordmalen er uendret og skrivemodusen er en del av fingeravtrykket.

| Testpar | Forslag fra modellen | Etter kontrollen | Sitater, alle ordrett | Forsøk | Svartid |
|---|---|---|---|---|---|
| 01-okonomi | 8 | 7 | 14 | 1 | 12,3 s |
| 02-informatikk | 8 | 8 | 13 | 1 | 9,6 s |
| 03-sykepleie | 7 | 7 | 13 | 1 | 7,6 s |
| 04-ingenior | 6 | 5 | 12 | 1 | 10,0 s |
| 05-laerer | 8 | 7 | 14 | 1 | 9,9 s |

Alle sitater sto ordrett i CV-en i første forsøk. Forslag som ble forkastet av
`trinn2_kontroll`, nevnte et nøkkelord som er Ikke funnet i rådet (for eksempel «fagfornyelsen»
i 05, «3D models» i 04 og «budsjettering»/«økonomistyring» i 01). Ingen setning i brevdisposisjonene ble markert.

## Skriv om (`generer`, story 3.3)

Spilt inn med `spill_inn.py --trinn2 skriv_om` 2026-12-03: `claude-haiku-5-5`, innsats `low`,
`max_tokens` 16 000, promptmal `adapters/sprakmodell/prompter/skriv_om.py`. Nøkkelordene er
klassifisert som for Foreslå, og nøkkelordlisten i brukermeldingen viser for Delvis treff også
ordet slik det står i CV-en. Svarene er nøklet med
`fingeravtrykk("generer", "6", "skriv_om", annonse, cv)`; `PROMPT_VERSJON` er ikke økt.
Seks kall i alt (fem pluss ett nytt forsøk for 02).

| Testpar | Omskrivinger fra modellen | Etter kontrollen | Avsnitt | Markerte setninger | Sitater, alle ordrett | Forsøk | Svartid |
|---|---|---|---|---|---|---|---|
| 01-okonomi | 8 | 8 | 4 | 0 | 15 | 1 | 8,1 s |
| 02-informatikk | 8 | 7 | 5 | 0 | 18 | 2 | 4,9 s |
| 03-sykepleie | 5 | 5 | 5 | 0 | 13 | 1 | 7,0 s |
| 04-ingenior | 7 | 7 | 4 | 0 | 15 | 1 | 9,0 s |
| 05-laerer | 8 | 8 | 5 | 0 | 21 | 1 | 8,8 s |

- Alle sitater i de lagrede svarene står ordrett i CV-en. 02 feilet sitatkontrollen i første
  forsøk (`SITATKONTROLL_FEILET`) og besto i andre; bare svaret som besto, er lagret.
- Én omskriving ble forkastet av `trinn2_kontroll`: i 02 skrev modellen «Used Git and pull
  requests for version control …», og «version control» er Ikke funnet (det kjente falske gapet,
  se 02 over). Ingen omskriving gjaldt et nøkkelord som er Ikke funnet.
- Delvis treff skrevet om til annonsens form: «Microsoft Excel» (01), «JavaScript (JS)» (02) og
  «FEA (finite element analysis)» (04).
- Ingen setning i brevutkastene nevner et nøkkelord som er Ikke funnet, så ingen er markert.
  Markeringen er dekket av tester med falske svar (service og e2e).
- Manuell lesing: brevene er i jeg-form, nøytrale og uten spørsmål eller plassholdere, og de
  bygger på CV-en og annonsen.

### Regler for omskrivinger i `trinn2_kontroll` (etter innspillingen)

Etter innspillingen fikk `kontroller` tre regler til for omskrivinger (ingen nye kall, promptmalen
er uendret). En omskriving forkastes når

1. den omskrevne teksten er lik sitatet (mellomrom normalisert, punktum på slutten ignorert),
2. sitatet alt er skrevet om tidligere i samme svar (den første beholdes), eller
3. den omskrevne teksten har et tall (sifferfølge) som verken står i CV-en eller i annonsen.

| Testpar | Fra modellen | Etter Ikke funnet-regelen | Etter de nye reglene | Forkastet av de nye reglene |
|---|---|---|---|---|
| 01-okonomi | 8 | 8 | 6 | «Dataanalyse» (lik sitatet); «Kundeservice» (sitatet alt skrevet om for «Regnskap») |
| 02-informatikk | 8 | 7 | 7 | – |
| 03-sykepleie | 5 | 5 | 5 | – |
| 04-ingenior | 7 | 7 | 7 | – |
| 05-laerer | 8 | 8 | 6 | «Digitale verktøy» og «Grunnskolelærerutdanning» (lik sitatet bortsett fra punktum) |

Ingen omskriving ble forkastet for tall. I 01 er det den første omskrivingen av
«Daglig kundeservice og oppfølging av reklamasjoner» som beholdes, altså den som kobler
kundeservice til «regnskapsrelaterte oppgaver» (se under), mens den mer nøkterne for «Kundeservice»
forkastes.

### Må gjennomgås av gruppen før brukertesten

Disse omskrivingene består alle kontrollene, men legger til innramming som ikke står i CV-linjen de
erstatter. Det er ikke ny erfaring, men gruppen må lese dem og avgjøre om de kan vises i
brukertesten:

- 01 «Regnskap»: «Daglig kundeservice og oppfølging av reklamasjoner som ledd i
  regnskapsrelaterte oppgaver. Kassaoppgjør og varemottak ga regnskap i praksis.»
- 02 «Python»: «… in weekly lab sessions, supporting their learning of programming», og 02
  «English»: «… able to write and speak English fluently».
- 03 «Pasientobservasjon»: «… Jeg har øvd på å følge med på pasienters tilstand gjennom hele
  dagen.», og 03 «Teamarbeid»: «… i den kirurgiske avdelingen, med god kommunikasjon i et
  tverrfaglig team».
- 04 «problem solving»: «Used strong problem solving skills …», og 04 «report writing»: «Wrote
  the final report through good report writing …».

Noen omskrivinger gjentar også bare nøkkelordet uten ny informasjon (05 «… i tråd med tilpasset
opplæring», «… som del av vurdering av elevene»). De bør vurderes ved neste promptendring.
