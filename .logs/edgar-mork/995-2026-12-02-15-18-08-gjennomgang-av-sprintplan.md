# Gjennomgang av sprintplan

## 2026-12-02 kl. 15:18 — Edgar Mork

### Oppgave
Hente siste endringer, gjøre klart for å bygge alle stories uten avbrudd med `/goal`, teste API-nøkkelen og gå gjennom sprintplanen.

### Plan
- `git pull` i begge repoene.
- Kontrollere verktøy og oppsett for ubemannet bygging.
- Teste nøkkelen i `.env` uten å vise den.
- Lese `epics.md`, `sprint-status.yaml`, PRD §9.1–§10 og relevante AD-er.

### Resultat
- G67-repoet ble spolt fram til `a8b8505`.
- Variabelnavnet i `.env` hadde en skrivefeil og ble rettet til `ANTHROPIC_API_KEY`. Et lite testkall til `claude-haiku-5-5` ga HTTP 200. `.env` ignoreres av Git.
- Sprintplanen: `sprint-status.yaml` har de samme 28 storyene som `epics.md`, og FR-dekningskartet dekker FR-1–FR-28. Funnene står under åpne punkter.
- Ingen planleggingsdokumenter er endret, og ingen kode er skrevet.

### Åpne punkter
- PRD §9.1 legger FR-1–FR-10 i trinn 1, men FR-1 og FR-2 ligger i Epic 2. Avgjør om fristen 2026-12-07 gjelder Epic 1 og 2 (16 stories).
- Ingen story har akseptansekriterier for `AnthropicKlient.generer` og promptmalen for trinn 2 (AD-6). Legg det til i story 3.2 og 3.3.
- Nøkkelordene i story 1.5 skrives fra fasiten, så SM-1 sier lite før ekte svar er spilt inn i story 2.2.
- Ved ubemannet bygging: avgjør om trinn kan bygges før suksesskriteriene for forrige trinn er nådd (SM-3 krever en person), og ta kuttregelen for trinn 3 inn i `/goal`-kommandoen.
- Avtale arbeidsdeling og gjennomgang med Fredrik før byggingen starter.

## 2026-12-02 kl. 15:22 — Edgar Mork

### Oppgave
Legge til de manglende akseptansekriteriene for tekstgenerering i trinn 2.

### Plan
- Utvide story 3.2 og 3.3 i `epics.md` ut fra AD-6, AD-11 og AD-20.

### Resultat
- Story 3.2 har nå kriterier for `AnthropicKlient.generer`, promptmalen for Foreslå og feilhåndteringen. Story 3.3 har kriterier for promptmalen for Skriv om.
- `sprint-status.yaml` er uendret, siden ingen stories er lagt til eller fjernet.

### Åpne punkter
- Ingen nye.

## 2026-12-02 kl. 15:44 — Edgar Mork

### Oppgave
Finne ut hva som mangler før alle stories kan bygges uten avbrudd med `/goal`, og ta de beslutningene som gjensto.

### Plan
- Kontrollere kjøremiljø, nøkler og verktøy mot ARCHITECTURE-SPINE (AD-1, AD-14) og `.bmad-loop/policy.toml`.
- Få beslutninger fra Edgar og skrive en ferdig `/goal`-kommando.

### Resultat
- Appen skal ikke kjøre i Docker (AD-1). Den kjøres lokalt med uv og Node.
- `ANTHROPIC_API_KEY` finnes i `.env`. `ENCRYPTION_KEY` og `JWT_SECRET` mangler, men genereres lokalt (demomodus lager dem selv, jf. AD-14).
- Verktøyene finnes: uv 0.12.7 med Python 3.12.14, Node 26.7, npm 11.19, git, og `gh` er logget inn.
- `bmad-build` venter på godkjenning ved hvert sjekkpunkt. Kommandoen bruker derfor `bmad-build-auto` for hver story.
- Edgar bestemte 2026-12-02: alle 28 stories (Epic 1–4) bygges. Trinn 3 (Epic 4) kuttes ved behov etter kuttregelen i PRD §9.1, slik at FR-17–FR-24 enten leveres samlet eller ikke i det hele tatt. Edgar endret dette senere samme dag: kommandoen pusher til `origin/main` etter hver story som er ferdig og har grønne tester, med `git pull --rebase` først.
- `/goal`-kommandoen er gitt i chatten. To punkter i `issues.md` er lukket.
- Playwright 1.65.2 ble testet i scratchpad-mappen: Chromium (headless) ble lastet ned til `%LOCALAPPDATA%/ms-playwright`, en klikktest virket, og et skjermbilde kunne leses. Agenten kan derfor kjøre Playwright-tester og se på skjermbilder. Ingen nettleserverktøy for interaktiv styring er koblet til økten.
- `/goal`-kommandoen med Playwright-tester og skjermbildekontroll er skrevet til `goal.md` i prosjektroten. Fila ble først lagt i `.gitignore` (`9cd2cc3`), men Edgar ville ha den i repoet. Endringen ble tilbakeført, og `goal.md` er committet.

### Åpne punkter
- SM-3, SM-4 og SM-8 må kontrolleres av en person etter byggingen.
- Legg `uv run pytest` i `verify.commands` i `.bmad-loop/policy.toml` når backend finnes (etter story 1.1).
- Sjekk kreditt og forbrukstak hos Anthropic før story 2.2 spiller inn ekte svar.
