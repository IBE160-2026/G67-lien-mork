# G67 — Sekstisju

Gruppeprosjekt i **IBE160 Programmering med KI** ved Høgskolen i Molde, høsten 2026 (15 studiepoeng).

Repoet inneholder gruppens applikasjon og dokumentasjon av utvikling, testing og kvalitetssikring med KI.

## Medlemmer

- Fredrik H Lien
- Edgar Mork

## Om appen

Seksti-sju er en lokal app som viser hvor godt en CV treffer en stillingsannonse: en score fra 0 til 100, hvilke nøkkelord fra annonsen som står i CV-en (med sitat), og hvilke som mangler. Appen kjører bare på din egen maskin.

## Dette trenger du

- **uv** (Python-verktøy, henter selv riktig Python-versjon). Installer etter [docs.astral.sh/uv/getting-started/installation](https://docs.astral.sh/uv/getting-started/installation/). Sjekk med `uv --version`.
- **Node.js 22 eller nyere** (med npm). Sjekk med:

  ```sh
  node --version
  ```

  Svaret skal begynne med `v22` eller høyere.
- **Git**.

Du trenger ingen API-nøkkel, database eller Docker for å prøve appen.

## Kom i gang (demomodus, uten nøkler)

Kjør stegene i en terminal (Git Bash, macOS/Linux-terminal eller PowerShell):

1. Klon repoet:

   ```sh
   git clone https://github.com/IBE160-2026/G67-lien-mork.git
   ```

2. Gå inn i mappen:

   ```sh
   cd G67-lien-mork
   ```

3. Installer backend (Python-pakkene):

   ```sh
   uv sync --directory backend
   ```

4. Installer verktøyene i roten:

   ```sh
   npm install
   ```

5. Installer frontend:

   ```sh
   npm install --prefix frontend
   ```

6. Kopier eksempelfila for innstillinger til `.env`. Finnes `.env` allerede, hopper du over dette steget; ellers overskriver du nøklene dine.

   - macOS, Linux og Git Bash:

     ```sh
     cp .env.example .env
     ```

   - PowerShell:

     ```powershell
     Copy-Item .env.example .env
     ```

7. Start appen (backend og frontend med én kommando):

   ```sh
   npm run dev
   ```

8. Åpne <http://localhost:3000> i nettleseren.

Et gult banner øverst viser at appen kjører i **demomodus**: den bruker ferdiginnspilte svar og kaller ikke KI. Du trenger ingen nøkkel. Velg et av de fem testparene for å se resultatet:

| Fagfelt        | Stilling                                                      | Språk   |
| -------------- | ------------------------------------------------------------- | ------- |
| Økonomi        | Trainee økonomi og regnskap – Nordvik Handel AS               | Norsk   |
| Informatikk    | Summer Intern, Software Developer – Fjordtech AS              | Engelsk |
| Sykepleie      | Sykepleier, vikariat – Medisinsk avdeling, Fjellheim sykehus  | Norsk   |
| Ingeniørfag    | Junior Mechanical Engineer – Nordic Offshore Systems          | Engelsk |
| Lærerutdanning | Lærer 1.–7. trinn, vikariat – Lysbakken skole                 | Norsk   |

Stopp appen med `Ctrl+C` i terminalen.

## Normal modus (med egen nøkkel)

I normal modus henter appen nøkkelord fra Claude. Da trenger du egne nøkler i `.env`:

- `DEMO_MODE=false`
- `ANTHROPIC_API_KEY`: din egen nøkkel fra Anthropic.
- `ENCRYPTION_KEY`: en Fernet-nøkkel. Lag en med:

  ```sh
  uv run --directory backend python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
  ```

- `JWT_SECRET`: minst 32 tegn. Lag en med:

  ```sh
  uv run --directory backend python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```

Med `DEMO_MODE=false` og en nøkkel i `.env` bruker `npm run dev` Claude til å hente nøkkelordene.

Mangler en av verdiene, eller er en av dem ugyldig, nekter appen å starte og sier hva som mangler. Del aldri `.env`; den står i `.gitignore` og skal ikke inn i Git.

## Demokonto

I demomodus finnes en ferdig demokonto med historikk. Logg inn med:

- E-post: `demo@seksti-sju.local`
- Passord: `demo1234`

Kontoen lages på nytt hver gang appen starter i demomodus. Den har én lagret analyse per testpar, med stillingstittelen som navn og forslagene fra Foreslå (trinn 2) lagret sammen med analysen. I tillegg har den en andre runde av sykepleie-testparet («… (runde 2)»), der én setning er lagt til CV-en. Testparene har ingen gap felles, så det er den andre runden som gjør at Historikk viser gap som går igjen. Analysene er lagret gjennom samme vei som «Lagre» i appen.

Demokontoen er felles: alle som logger inn med den, kan endre eller slette dataene. Alt tilbakestilles neste gang appen starter.

Du kan også opprette egne kontoer i demomodus, men de forsvinner når appen startes på nytt, fordi `demo.db` slettes og lages på nytt ved hver oppstart. Demokontoen finnes ikke i normal modus.

## Kjøre med Docker (valgfritt)

Du trenger ikke Docker; `npm run dev` er den vanlige måten å starte appen på. Har du Docker Desktop (med WSL 2 og virtualisering slått på i Windows), kan du også starte appen i containere:

```
docker compose up --build
```

Åpne så <http://localhost:3000>. Stopp med `Ctrl+C`, eller `docker compose down` hvis du startet med `-d`.

- Innstillingene leses fra `.env` når containerne starter, på samme måte som over: `DEMO_MODE=true` gir demomodus, `DEMO_MODE=false` krever nøklene. Nøklene bygges aldri inn i bildene.
- Databasen ligger i Docker-volumet `data`, så kontoer og analyser i normal modus blir liggende mellom omstarter. `docker compose down -v` sletter dem.
- Bare port 3000 åpnes, og bare på denne maskinen. Backend nås bare fra frontend-containeren.
- Har du endret koden, bygger `--build` bildene på nytt.

Stopp en `npm run dev` som kjører, før du starter Docker-oppsettet, siden begge bruker port 3000.

## Tester

Kjør kommandoene én linje om gangen fra roten av repoet (virker i Git Bash, PowerShell og macOS/Linux).

Backend:

```sh
cd backend
uv run pytest
cd ..
```

Frontend (typesjekk, enhetstester, lint og nettlesertester):

```sh
cd frontend
npm run typecheck
npm test
npm run lint
npm run e2e
cd ..
```

Nettlesertestene (`npm run e2e`) starter appen selv i demomodus på port 3000 og 8000. Stopp derfor en `npm run dev` som kjører, før du starter dem.

Første gang må du kanskje installere nettleseren Playwright bruker. Kjør i `frontend`:

```sh
npx playwright install chromium
```

## Feilsøking

- **Port 3000 eller 8000 er i bruk.** Appen bruker port 3000 (frontend) og 8000 (backend). Stopp det andre programmet som bruker porten, for eksempel en tidligere `npm run dev` som fortsatt kjører, og start på nytt. Slik finner du hva som holder porten (bytt `3000` med `8000` ved behov):
  - Windows: `netstat -ano | findstr :3000` (siste tall er prosess-id-en; stopp den i Oppgavebehandling).
  - macOS/Linux: `lsof -i :3000`.
- **`uv` blir ikke funnet.** Installer uv etter lenken over, og åpne en ny terminal slik at `PATH` oppdateres. Sjekk med `uv --version`.
- **«Seksti-sju kan ikke starte i normal modus (DEMO_MODE=false)»** fulgt av en liste med nøkler som mangler: Sett verdiene som står i listen i `.env` (se «Normal modus»), eller sett `DEMO_MODE=true` for å kjøre uten nøkler.
- **«Seksti-sju kan ikke starte: DEMO_MODE må være true eller false.»** Rett `DEMO_MODE` i `.env` til `true` eller `false`.
- **Siden viser en feilmelding rett etter oppstart.** Siden venter litt på backend selv; kommer feilen likevel, trykk «Prøv igjen» når terminalen viser `Uvicorn running on http://127.0.0.1:8000`.
- **Feil Node-versjon.** Sjekk med `node --version`. Appen trenger Node.js 22 eller nyere.
