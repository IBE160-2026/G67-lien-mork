# Story 4.8: Demokonto med historikk

## 2026-12-04 kl. 16:49 — Edgar Mork

### Oppgave
Implementere story 4.8 (FR-27) etter `.docs/implementation-artifacts/spec-4-8-demokonto-med-historikk.md`: en ferdig demokonto med historikk og gap som går igjen, for sensor, i demomodus.

### Plan
- Spec: [spec-4-8-demokonto-med-historikk.md](../../.docs/implementation-artifacts/spec-4-8-demokonto-med-historikk.md).
- bmad-build-auto: implementering med subagent, fire review-agenter, triage og patcher.

### Resultat
- `seed_demokonto` i `services/historikk.py` oppretter `demo@seksti-sju.local` / `demo1234` og lagrer én analyse per testpar, med Foreslå-svaret, gjennom `HistorikkService.lagre` (samme vei som `POST /api/analyser`). I tillegg lagres en runde 2 av `03-sykepleie` med én nøytral setning lagt til CV-en, slik at gap går igjen, fordi testparene ikke deler noe gap.
- `main.py` seeder bare i demomodus når appen selv åpner `demo.db`, og etter oppvarmingen av språkdetektoren. Feiler seedingen, logges feiltypen og oppstarten stopper med `OppstartFeil`.
- I testene er seedingen opt-in (markøren `demokonto` i conftest), slik at backend-testene tar ca. 84 s i stedet for 183 s.
- README-en har fått seksjonen «Demokonto».
- Rettet en ustabil fokustest fra Epic 3: `Trinn2` i `app/forbedre/page.tsx` flyttet fokus i `requestAnimationFrame` før React hadde committet. Fokus flyttes nå i en effekt.
- Tester: backend 877, vitest 154, typecheck og lint rene, Playwright 155/155.

### Åpne punkter
- Ingen nye.
