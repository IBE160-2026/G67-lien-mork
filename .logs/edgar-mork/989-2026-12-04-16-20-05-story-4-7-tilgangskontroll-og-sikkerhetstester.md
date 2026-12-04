# Story 4.7: Tilgangskontroll og sikkerhetstester

## 2026-12-04 kl. 16:20 — Edgar Mork

### Oppgave
Implementere story 4.7 (FR-24, SM-7, SM-9) etter `.docs/implementation-artifacts/spec-4-7-tilgangskontroll-og-sikkerhetstester.md`: bevise automatisk at ingen konto når en annen kontos data, og at innhold er kryptert, passord hashet og loggene fri for persondata.

### Plan
- Spec: [spec-4-7-tilgangskontroll-og-sikkerhetstester.md](../../.docs/implementation-artifacts/spec-4-7-tilgangskontroll-og-sikkerhetstester.md).
- bmad-build-auto: implementering med subagent, fire review-agenter, triage og patcher.

### Resultat
- Ny `backend/tests/test_tilgang.py`: A mot Bs id på alle id-ruter gir 404 byte-identisk med en tilfeldig id, og Bs rader er uendret. Lister, gap og Mine data viser ikke Bs data. Lagring med Bs `lagret_cv_id` lager en ny CV for A. En signaturtest krever `konto_id` på innholdsfunksjoner, og en AST-test krever et `<Modell>.konto_id ==`-filter i alle `select`/`update`/`delete` mot innholdstabellene (også `select_from`). Begge testene har en selvtest.
- Ny `backend/tests/test_sikkerhet.py` (SM-9): ingen klartekst i noen tabell (listet fra `sqlite_master`), bcrypt-hash, ingen CV-setning, e-post eller passord i loggene (også DEBUG og feilede innlogginger), og Mine data er lik antall rader i databasen.
- Ny `backend/tests/kontoapp.py` (felles hjelper). `test_mine_data.py` bruker den.
- E2e: «Åpne» med 404 viser «Fant ikke dette.», og økten er urørt.
- Ingen lekkasjer funnet; ingen appkode endret.
- Review: 9 patcher, alle testforbedringer. Falske funn og funn utenfor omfanget er avvist.
- Tester: backend 864, vitest 154, typecheck og lint rene, Playwright 150/150.

### Åpne punkter
- Ingen nye.
