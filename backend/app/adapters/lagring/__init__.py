"""Lagringsadapteren (AD-12): SQLite via SQLAlchemy. Eneste pakke som importerer `sqlalchemy`.

`apne_lagring` bygger motoren for databasefila fra innstillingene (`demo.db` eller
`app.db` i `backend/`) og oppretter tabellene med `create_all`. Med `ny_fil=True`
(demomodus, AD-14) slettes fila først, slik at hver oppstart begynner tomt. Uten fil
(`database_fil=None`) brukes SQLite i minnet med én delt tilkobling (tester og
skjemaeksport).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy import URL, Engine, create_engine, event
from sqlalchemy.exc import DatabaseError, OperationalError
from sqlalchemy.pool import StaticPool

from app.adapters.lagring.kryptering import Kryptering
from app.adapters.lagring.repo import (
    AnalyseListeRad,
    AnalyseRad,
    AnalyseResultatRad,
    KontoRad,
    LagretCvListeRad,
    LagretCvRad,
    LagretCvUtdragRad,
    Lagring,
    MineDataRad,
)

__all__ = [
    "DatabaseLaast",
    "DatabaseUtilgjengelig",
    "AnalyseListeRad",
    "AnalyseRad",
    "AnalyseResultatRad",
    "KontoRad",
    "LagretCvListeRad",
    "LagretCvRad",
    "LagretCvUtdragRad",
    "MineDataRad",
    "Kryptering",
    "Lagring",
    "apne_lagring",
    "lag_motor",
]

# Filer SQLite kan legge ved siden av databasen.
_SIDEFILER = ("-journal", "-wal", "-shm")


class DatabaseLaast(Exception):
    """Databasefila kunne ikke slettes (f.eks. fordi en annen prosess har den åpen)."""


class DatabaseUtilgjengelig(Exception):
    """Databasefila kunne ikke åpnes eller tabellene ikke opprettes (f.eks. ødelagt fil)."""


def _sla_pa_fremmednokler(tilkobling: Any, _post: Any) -> None:
    markor = tilkobling.cursor()
    markor.execute("PRAGMA foreign_keys=ON")
    markor.close()


def lag_motor(database_fil: Path | None) -> Engine:
    """Motor for fila, eller for SQLite i minnet når `database_fil` er `None`."""
    # Rutene kjører i FastAPIs trådpool, så tilkoblingen kan brukes fra flere tråder.
    tilkobling = {"check_same_thread": False}
    if database_fil is None:
        motor = create_engine("sqlite://", connect_args=tilkobling, poolclass=StaticPool)
    else:
        url = URL.create("sqlite", database=str(database_fil))
        motor = create_engine(url, connect_args=tilkobling)
    event.listen(motor, "connect", _sla_pa_fremmednokler)
    return motor


def _slett_databasefil(database_fil: Path) -> None:
    for sti in (database_fil, *(database_fil.with_name(database_fil.name + s) for s in _SIDEFILER)):
        try:
            sti.unlink(missing_ok=True)
        except OSError as feil:
            raise DatabaseLaast(str(database_fil.name)) from feil


def apne_lagring(database_fil: Path | None, encryption_key: str, *, ny_fil: bool) -> Lagring:
    """Lagringen med tabellene opprettet. `ny_fil=True` sletter databasefila først (demomodus)."""
    if database_fil is not None and ny_fil:
        _slett_databasefil(database_fil)
    lagring = Lagring(lag_motor(database_fil), Kryptering(encryption_key))
    try:
        lagring.opprett_tabeller()
    except (OperationalError, DatabaseError) as feil:
        lagring.lukk()
        # Unntaksteksten kan ha stier og SQL; bare filnavnet går videre.
        navn = "minnet" if database_fil is None else database_fil.name
        raise DatabaseUtilgjengelig(navn) from feil
    return lagring
