# Story 2.1: Ekte nøkkelord fra Claude

## 2026-12-03 kl. 01:21 — Edgar Mork

### Oppgave
Implementere story 2.1 etter `.docs/implementation-artifacts/spec-2-1-ekte-nokkelord-fra-claude.md`: `AnthropicKlient` for `hent_nokkelord` i normal modus, promptmal med `PROMPT_VERSJON = "2"`, feiloversetting til `UGYLDIG_SVAR`/`TIDSAVBRUDD`/`INTERN_FEIL`, og tester med falsk klient (ingen ekte API-kall, ingen commit).

### Plan
- Lese spec, arkitektur-spine og epic-2-context; inspisere `anthropic==2.14.0` i `.venv` (`Messages.parse`, `output_config`, `StopReason`, unntaksklasser).
- Legge til avhengigheten, skrive promptmal og adapter, koble inn i `main.py`.
- Nøkle om de håndskrevne opptakene fra `ferdiginnspilt/1/` til `ferdiginnspilt/2/` via `Testsett`.
- Tester: adapter med falsk klient + SDK mot lokal `httpx2.MockTransport`, rute-/servicetester, normal modus med stubb.

### Resultat
- `backend/pyproject.toml`, `uv.lock`: `anthropic==2.14.0` (drar inn `httpx2`).
- Ny `backend/app/adapters/sprakmodell/anthropic_klient.py` (eneste `anthropic`-import; `timeout=30`, `max_retries=0`; `INNSATS_NOKKELORD="low"`, `MAKS_TOKENS_NOKKELORD=4000`; formsjekk 1–3 ord, ≤60 tegn, ≤15 nøkkelord; `generer` → `INTERN_FEIL`, `har_svar` → True).
- Ny `prompter/nokkelord.py` (`SYSTEM`, `lag_brukermelding`); `PROMPT_VERSJON` "1" → "2".
- `.docs/testdata/ferdiginnspilt/1/` fjernet, samme innhold byte-for-byte under `ferdiginnspilt/2/` med nye fingeravtrykk.
- `main.py` bygger `AnthropicKlient` i normal modus; `AnalyseService` bygges alltid. Kommentar i `api/avhengigheter.py` oppdatert.
- Tester: ny `tests/test_anthropic_klient.py`; oppdatert `test_analyse_rute.py` (normal modus med stubb → 200), `test_arkitektur.py` (bare `anthropic_klient.py` importerer `anthropic`), `test_demo_rute.py`.
- Verifisert: `uv run pytest` 326 bestått; `npm run typecheck`, `npm test` (78) og `npm run e2e` (55) bestått. OpenAPI uendret.
- Ukommittert (brukeren ba om ingen commit), også denne loggen.
- Etter gjennomgang fra koordinator:
  - Annonsen escapes (`<`/`>`) inne i `<stillingsannonse>`, og promptmalen nevner de harde grensene.
  - 400/404/422 gir nå `INTERN_FEIL` og prøves ikke på nytt. Dette avviker fra specen, som sa at alle `APIStatusError` skulle gi `UGYLDIG_SVAR`.
  - Bare `pydantic.ValidationError`/`JSONDecodeError` regnes som tolkefeil.
  - Nøkkelord og tittel trimmes, og en tom tittel gir `UGYLDIG_SVAR`.
  - `api_key` er påkrevd, og `base_url` er satt fast. Docstringen advarer mot `ANTHROPIC_LOG`.
  - `httpx2==2.17.0` er lagt til i dev-avhengighetene.
  - Nye tester i normal modus med ekte `AnthropicKlient` og falsk SDK-klient.
  - De berørte testfilene ga 95 bestått.

### Åpne punkter
- I normal modus gir `har_svar` alltid True, så `trinn2_tilgjengelig` blir true før trinn 2 finnes (Epic 3); `generer` gir `INTERN_FEIL` til da.
- Promptmalen og `effort=low` er ikke prøvd mot ekte Claude; kontrolleres når svar spilles inn i story 2.2.
