/goal Bygg alle stories i .docs/implementation-artifacts/sprint-status.yaml i rekkefølge, Epic 1 → 2 → 3 → 4, til hver story er done eller kuttet etter regelen under.

Arbeidsmåte:
- Én story om gangen med skillen bmad-build-auto. Ikke bruk bmad-build, for den venter på godkjenning.
- Følg ARCHITECTURE-SPINE.md (AD-1–AD-23) og epics.md. Ingen Docker, Postgres eller andre nye eksterne tjenester.
- Etter hver story: kjør backendtestene (`uv run pytest` i backend/), frontendens typesjekk og tester, og Playwright-testene (når de finnes). Alt skal være grønt før neste story. Commit lokalt med en norsk melding.
- Push etter hver story som er ferdig og har grønne tester: kjør `git pull --rebase origin main`, kjør testene på nytt hvis det kom inn nye commits, og deretter `git push origin main`. Bruk aldri --force eller --no-verify. Får du en rebasekonflikt du ikke kan løse trygt, eller blir pushen avvist: kjør `git rebase --abort`, stopp og forklar hva som skjedde.
- Når backend/ finnes etter story 1.1: legg "uv run pytest" (kjørt i backend/) i verify.commands i .bmad-loop/policy.toml.
- Hvis `.env` mangler ENCRYPTION_KEY eller JWT_SECRET: generer dem lokalt (en Fernet-nøkkel, og en tilfeldig streng på minst 32 tegn). Skriv aldri nøkler i output, logger eller commits, og kontroller at .env og *.db aldri blir committet.
- Bruk Anthropic-API-et bare der en story krever det (2.1, 2.2, 3.2, 3.3 og kontrollen av promptmalene). Hold forbruket lavt, og stopp med en tydelig melding hvis kallene feiler på grunn av kreditt eller kvote.
- Suksesskriterier som krever en person (SM-3, SM-4, SM-8): ikke vent på dem. Før dem som åpne punkter i .logs/edgar-mork/issues.md og fortsett.
- Er noe uklart: velg det som passer best med PRD-en og AD-ene, skriv ned valget i sesjonsloggen og fortsett.

Playwright:
- Installer @playwright/test i frontend/ i story 1.1 (Chromium er allerede lastet ned til %LOCALAPPDATA%/ms-playwright; kjør `npx playwright install chromium` bare hvis den mangler). Legg til et npm-skript for e2e-testene, og legg Playwright-mapper for rapporter og testresultater i .gitignore.
- Playwright-konfigurasjonen starter appen selv i demomodus (webServer), slik at testene kjører uten nett og uten API-nøkkel.
- Fra story 1.7 og utover: skriv eller utvid e2e-tester for hver story som endrer brukerflaten, og kjør dem sammen med de andre testene før commit.
- Ta skjermbilder av nye eller endrede sider på mobilbredde (390 px) og skrivebordsbredde (1280 px), se på dem, og rett åpenbare feil mot DESIGN.md, EXPERIENCE.md og mockupene før storyen settes til done. Skjermbildene committes ikke.
- Story 1.11: Playwright-testen av demoflyten fra testparvalg til resultat er påkrevd, ikke valgfri.
- Epic 3 og 4: e2e-tester for Forbedre (begge skrivemodusene) og, hvis Epic 4 bygges, for registrering, innlogging, lagring, historikk og sletting med demokontoen.

Kuttregel for trinn 3 (PRD §9.1):
- Epic 4 (FR-17–FR-24, FR-27) leveres samlet eller ikke i det hele tatt.
- Start Epic 4 bare når Epic 1–3 er done og alle tester er grønne.
- Hvis en story i Epic 4 ikke kan fullføres etter to forsøk, eller den er blokkert: fjern alle commits fra Epic 4 med git revert (aldri reset av commits som er pushet), sett storyene i Epic 4 tilbake til backlog med merknaden «kuttet etter kuttregelen», kontroller at demomodus uten demokonto fortsatt virker (også Playwright-testene), og push revert-commitene.

Målet er nådd når:
- Epic 1–3 er done, og Epic 4 er enten done eller kuttet.
- Alle tester er grønne, også Playwright-testene.
- `npm run dev` starter appen i demomodus fra en ren checkout når man følger README-en.
- Økten er logget med sesjonslogg-skillen, og alt er pushet til origin/main.
