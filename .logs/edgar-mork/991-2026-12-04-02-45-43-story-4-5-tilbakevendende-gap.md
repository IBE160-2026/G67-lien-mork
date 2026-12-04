# Story 4.5: Tilbakevendende gap

## 2026-12-04 kl. 02:45 — Edgar Mork

### Oppgave
Implementere story 4.5 (FR-21) etter `.docs/implementation-artifacts/spec-4-5-tilbakevendende-gap.md`: `GET /api/gap` regnet ut ved lesing fra lagrede øyeblikksbilder, og seksjonen «Gap som går igjen» i Historikk.

### Plan
- Spec: [spec-4-5-tilbakevendende-gap.md](../../.docs/implementation-artifacts/spec-4-5-tilbakevendende-gap.md).
- Ny adaptermetode som bare dekrypterer analyseresultatet, så gruppering i `services/historikk.py` med `samme_nokkelord(..., med_synonymer=False)` per språk, så rute, typer, frontendseksjon, tester og skjermbilder.

### Resultat
- Backend: `Lagring.list_analyseresultater` (repo.py), `finn_tilbakevendende_gap` + `HistorikkService.tilbakevendende_gap` (historikk.py), `TilbakevendendeGapUt`/`GapSvar` (skjema.py), ny `api/gap.py` registrert i `main.py`. Nøkkelord telles én gang per analyse, grupperes innen samme `sprak`, tekst fra nyeste analyse, sortert antall synkende og så tekst. Uleselige øyeblikksbilder hoppes over (logges med id).
- Frontend: `hentGap` i `lib/api.ts`, ny `components/GapSomGarIgjen.tsx`, koblet inn i `app/historikk/page.tsx` med egen «Prøv igjen». `npm run typer` regenererte `api-typer.ts`/`openapi.json`.
- Tester: `backend/tests/test_tilbakevendende_gap.py` (18), `frontend/e2e/gap.spec.ts` (5), enhetstester for `hentGap`. Backend 836 grønne; vitest 147; typecheck og lint rene; e2e 140/141 i full kjøring, der én feil i `lagre.spec.ts` (fokus-timing) var grønn ved ny kjøring.
- Skjermbilder i `frontend/test-results/skjermbilder/gap-*.png` (390/1280, lys/mørk) ble sett over uten avvik.
- Ingenting committet i første økt (oppdragsgiver ba eksplisitt om ikke å committe). Fullført 2026-12-04 etter at brukeren ba om å fortsette målet: full verifisering kjørt, committet og pushet.
- Fortsettelse 2026-12-04: full e2e avdekket at «lagre på nytt med PUT» feilet på `toBeFocused`. Årsak: `LagreKnapp` flyttet fokus i `requestAnimationFrame`, som kunne kjøre før React fjernet den modale dialogen, mens knappen bak var inert. Fokus flyttes nå i en effekt når `apen` blir false. Testen passerte 5 av 5 ganger med `--repeat-each=5`.
- ESLint ignorerer nå `playwright-report/` og `test-results/`. En feilet e2e-kjøring etterlot trace-filer som ga 2955 lintproblemer.

### Åpne punkter
- Testparene deler ingen Ikke funnet-nøkkelord på tvers (01 og 03 er norske uten felles gap). Story 4.8 krever at minst ett gap går igjen i demokontoen, så seedingen må lagre et testpar to ganger eller lignende.
- ~~`lagre.spec.ts` «lagre på nytt med PUT» feilet én gang på `toBeFocused`~~: løst 2026-12-04.
