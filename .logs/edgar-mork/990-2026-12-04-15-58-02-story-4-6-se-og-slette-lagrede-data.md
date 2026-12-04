# Story 4.6: Se og slette lagrede data

## 2026-12-04 kl. 15:58 — Edgar Mork

### Oppgave
Implementere story 4.6 (FR-22, FR-23, SM-6) etter `.docs/implementation-artifacts/spec-4-6-se-og-slette-lagrede-data.md`: Mine data-siden med oversikt og sletting av analyse, CV og konto.

### Plan
- Spec: [spec-4-6-se-og-slette-lagrede-data.md](../../.docs/implementation-artifacts/spec-4-6-se-og-slette-lagrede-data.md). Code Map, oppgaver og akseptkriterier ble skrevet ut fra utkastet.
- bmad-build-auto: implementering med subagent, fire review-agenter (blind, edge case, verification gap, intent), triage og patcher.

### Resultat
- Backend: `slett_analyse`, `slett_lagret_cv`, `slett_konto` og `mine_data` i `repo.py` med eksplisitt sletting per tabell i én transaksjon. Rutene `GET /api/mine-data`, `DELETE /api/analyser/{id}`, `DELETE /api/cver/{id}` og `DELETE /api/konto` (204, cookien slettes). Gammel token gir `IKKE_INNLOGGET`.
- Frontend: `/mine-data` med `BekreftDialog` (fokus på Avbryt, fokusfelle, Esc = Avbryt). «Mine data» er lagt til i toppfeltet og fanelinjen. `lagring_glemt` sendes når analysen som er åpen i økten slettes.
- Review: 41 funn. 6 patcher: oppdatering av listen ved alle mislykkede slettinger, `router.replace("/")` etter kontosletting, «Teksten kan ikke vises.», test for CV som ikke kan dekrypteres, strengere sjekk av passordlekkasje, utdatert kommentar. 1 utsatt: analyser som ikke kan dekrypteres vises ikke på Mine data.
- Den ustabile `historikk.spec.ts:194` (sammenlignet sideteksten mens knappen viste «Laster …») venter nå på «Lag forslag».
- Tester: backend 851, vitest 154, typecheck og lint rene, Playwright 149/149.

### Åpne punkter
- Analyser som ikke kan dekrypteres (f.eks. etter byttet ENCRYPTION_KEY) vises ikke på Mine data og kan bare slettes via CV-en eller kontoen.
