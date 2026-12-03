"""Skriver appens OpenAPI-skjema som JSON til fila som gis som argument (AD-16).

Appen bygges med demoinnstillinger, så ingen `.env` eller nøkler trengs. Kjøres fra
repo-roten med `npm run typer`, som lager `frontend/lib/api-typer.ts` av fila:

    uv run --directory backend python -m scripts.eksporter_openapi ../frontend/lib/openapi.json

Fila skrives først til en midlertidig fil og byttes inn med `os.replace`, slik at en
feil underveis aldri etterlater en halvskrevet `openapi.json`.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from app.adapters.lagring import apne_lagring
from app.config import les_innstillinger
from app.main import lag_app

# En .env-sti som ikke finnes: skjemaet skal aldri avhenge av lokale innstillinger.
_INGEN_ENV = Path(__file__).resolve().parent / "finnes-ikke.env"


def openapi_json() -> str:
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=_INGEN_ENV)
    # Database i minnet: eksporten skal ikke slette `demo.db` for en app som kjører.
    app = lag_app(innstillinger, lagring=apne_lagring(None, innstillinger.encryption_key, ny_fil=False))
    return json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"


def skriv(mal: Path) -> None:
    innhold = openapi_json().encode("utf-8")
    midlertidig = mal.with_name(mal.name + ".tmp")
    try:
        # Bytes, ikke tekst: LF skal ikke bli CRLF på Windows.
        midlertidig.write_bytes(innhold)
        os.replace(midlertidig, mal)
    finally:
        midlertidig.unlink(missing_ok=True)


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Bruk: python -m scripts.eksporter_openapi <utfil.json>", file=sys.stderr)
        return 2
    skriv(Path(argv[0]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
