"""Konfigurasjon. Eneste sted i koden som leser miljøvariabler (AD-7, AD-14).

Verdier leses fra prosessens miljø og fra `.env` i repo-roten. Prosessens miljø går
foran `.env`, og en tom verdi regnes som manglende. Mangler `DEMO_MODE`, kjører appen
i demomodus. I normal modus nekter appen å starte med manglende eller ugyldige nøkler;
feilmeldingen navngir variablene, aldri verdiene.

`DATA_DIR` er valgfri: er den satt, ligger databasefila der i stedet for i `backend/`
(brukes av Docker-oppsettet, så databasen kan ligge i et volum).
"""

from __future__ import annotations

import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.fernet import Fernet

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FIL = Path(__file__).resolve().parents[2] / ".env"

MODELL = "claude-haiku-5-5"

# Demokontoen (AD-14). Gjentas i README.
DEMO_EPOST = "demo@seksti-sju.local"
DEMO_PASSORD = "demo1234"

DEMO_DATABASE = "demo.db"
NORMAL_DATABASE = "app.db"

MIN_JWT_LENGDE = 32

_SANNE = {"true", "1", "ja", "yes", "on"}
_USANNE = {"false", "0", "nei", "no", "off"}


class OppstartFeil(Exception):
    """Appen kan ikke starte med denne konfigurasjonen. Meldingen har aldri verdier."""


@dataclass(frozen=True)
class Innstillinger:
    demomodus: bool
    anthropic_api_key: str | None = field(repr=False)
    encryption_key: str = field(repr=False)
    jwt_secret: str = field(repr=False)
    database_fil: Path
    modell: str = MODELL


def _les_env_fil(sti: Path) -> dict[str, str]:
    """Leser enkle `KEY=VALUE`-linjer. Kommentarer og tomme linjer hoppes over."""
    verdier: dict[str, str] = {}
    try:
        innhold = sti.read_text(encoding="utf-8-sig")
    except (FileNotFoundError, IsADirectoryError):
        return verdier
    for linje in innhold.splitlines():
        linje = linje.strip()
        if not linje or linje.startswith("#") or "=" not in linje:
            continue
        nokkel, _, verdi = linje.partition("=")
        nokkel = nokkel.strip()
        if nokkel.startswith("export "):
            nokkel = nokkel[len("export ") :].strip()
        verdi = verdi.strip()
        if len(verdi) >= 2 and verdi[0] == verdi[-1] and verdi[0] in {"'", '"'}:
            verdi = verdi[1:-1]
        if nokkel:
            verdier[nokkel] = verdi
    return verdier


def _gyldig_fernet(nokkel: str | None) -> bool:
    if not nokkel:
        return False
    try:
        Fernet(nokkel.encode("utf-8"))
    except (ValueError, TypeError):
        return False
    return True


def les_innstillinger(
    miljo: Mapping[str, str] | None = None,
    env_fil: Path | None = None,
) -> Innstillinger:
    """Bygger innstillingene. Kaster `OppstartFeil` i normal modus med ugyldige nøkler."""
    prosess = os.environ if miljo is None else miljo
    fra_fil = _les_env_fil(ENV_FIL if env_fil is None else env_fil)

    def hent(navn: str) -> str | None:
        for kilde in (prosess, fra_fil):
            verdi = kilde.get(navn)
            if verdi is not None and verdi.strip() != "":
                return verdi.strip()
        return None

    demo_verdi = hent("DEMO_MODE")
    if demo_verdi is None:
        demomodus = True
    elif demo_verdi.lower() in _SANNE:
        demomodus = True
    elif demo_verdi.lower() in _USANNE:
        demomodus = False
    else:
        raise OppstartFeil(
            "Seksti-sju kan ikke starte: DEMO_MODE må være true eller false. "
            "Rett verdien i .env."
        )

    api_nokkel = hent("ANTHROPIC_API_KEY")
    krypteringsnokkel = hent("ENCRYPTION_KEY")
    jwt_hemmelighet = hent("JWT_SECRET")

    if demomodus:
        # I demomodus lages midlertidige nøkler i minnet når de mangler eller er ugyldige.
        if not _gyldig_fernet(krypteringsnokkel):
            krypteringsnokkel = Fernet.generate_key().decode("ascii")
        if jwt_hemmelighet is None or len(jwt_hemmelighet) < MIN_JWT_LENGDE:
            jwt_hemmelighet = secrets.token_urlsafe(48)
    else:
        problemer: list[str] = []
        if api_nokkel is None:
            problemer.append("ANTHROPIC_API_KEY mangler")
        if krypteringsnokkel is None:
            problemer.append("ENCRYPTION_KEY mangler")
        elif not _gyldig_fernet(krypteringsnokkel):
            problemer.append("ENCRYPTION_KEY er ikke en gyldig Fernet-nøkkel")
        if jwt_hemmelighet is None:
            problemer.append("JWT_SECRET mangler")
        elif len(jwt_hemmelighet) < MIN_JWT_LENGDE:
            problemer.append(f"JWT_SECRET er kortere enn {MIN_JWT_LENGDE} tegn")
        if problemer:
            raise OppstartFeil(
                "Seksti-sju kan ikke starte i normal modus (DEMO_MODE=false):\n"
                + "\n".join(f"  - {p}" for p in problemer)
                + "\nSett verdiene i .env, eller sett DEMO_MODE=true for å kjøre uten nøkler."
            )

    assert krypteringsnokkel is not None and jwt_hemmelighet is not None
    datamappe = hent("DATA_DIR")
    katalog = Path(datamappe) if datamappe is not None else BACKEND_DIR
    return Innstillinger(
        demomodus=demomodus,
        anthropic_api_key=api_nokkel,
        encryption_key=krypteringsnokkel,
        jwt_secret=jwt_hemmelighet,
        database_fil=katalog / (DEMO_DATABASE if demomodus else NORMAL_DATABASE),
    )
