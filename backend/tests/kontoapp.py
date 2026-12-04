"""Felles hjelpere for tester av lagrede data gjennom hele appen (story 4.6 og 4.7).

Én app i demomodus med databasen i en fil, slik at radene kan leses direkte med `sqlite3`.
Testene bygger én app per modul (bcrypt gjør hver registrering dyr).
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from app.adapters.lagring import apne_lagring
from app.adapters.testsett import Testpar
from app.config import Innstillinger, les_innstillinger
from app.main import lag_app

PASSORD = "hemmelig-passord-42"
INNHOLDSTABELLER = ("analyse", "lagret_cv")


class KontoApp:
    """Appen med databasefila og en teller for unike e-postadresser."""

    def __init__(self, fil: Path, innstillinger: Innstillinger, epost_prefiks: str) -> None:
        self.fil = fil
        self.app = lag_app(innstillinger, lagring=apne_lagring(fil, innstillinger.encryption_key, ny_fil=True))
        self._prefiks = epost_prefiks
        self._teller = 0

    def ny_epost(self) -> str:
        self._teller += 1
        return f"{self._prefiks}{self._teller}@eksempel.no"

    def ny_klient(self, innlogget: bool = True, epost: str | None = None) -> TestClient:
        assert innlogget or epost is None, "epost brukes bare når klienten logges inn"
        klient = TestClient(self.app, raise_server_exceptions=False)
        if innlogget:
            epost = epost or self.ny_epost()
            assert klient.post("/api/konto", json={"epost": epost, "passord": PASSORD, "samtykke": True}).status_code == 201
            assert klient.post("/api/konto/logg-inn", json={"epost": epost, "passord": PASSORD}).status_code == 200
        return klient

    def sql(self, sporring: str, *parametre: object) -> list[tuple]:
        with closing(sqlite3.connect(self.fil)) as db:
            return db.execute(sporring, parametre).fetchall()

    def antall(self, tabell: str, konto_id: str) -> int:
        kolonne = "id" if tabell == "konto" else "konto_id"
        ((antall,),) = self.sql(f"SELECT COUNT(*) FROM {tabell} WHERE {kolonne} = ?", konto_id)
        return antall

    def rader(self, konto_id: str) -> dict[str, int]:
        return {t: self.antall(t, konto_id) for t in (*INNHOLDSTABELLER, "konto")}

    def dump(self, konto_id: str) -> dict[str, list[tuple]]:
        """Alle kontoens rader i innholdstabellene, rå fra databasen."""
        return {t: self.sql(f"SELECT * FROM {t} WHERE konto_id = ? ORDER BY id", konto_id) for t in INNHOLDSTABELLER}


def bygg_kontoapp(mappe: Path, epost_prefiks: str) -> KontoApp:
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=mappe / "finnes-ikke.env")
    return KontoApp(mappe / "demo.db", innstillinger, epost_prefiks)


def konto_id(klient: TestClient) -> str:
    return klient.get("/api/konto/meg").json()["konto"]["id"]


def lagre_kropp(klient: TestClient, p: Testpar, navn: str, lagret_cv_id: str | None = None) -> dict:
    """Analyserer testparet og gir kroppen til `POST`/`PUT /api/analyser`."""
    analyse = klient.post("/api/analyse", json={"cv": p.cv, "annonse": p.annonse}).json()
    kropp = {
        "navn": navn,
        "cv": p.cv,
        "annonse": p.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
    }
    if lagret_cv_id:
        kropp["lagret_cv_id"] = lagret_cv_id
    return kropp


def lagre(klient: TestClient, p: Testpar, navn: str, lagret_cv_id: str | None = None) -> dict:
    svar = klient.post("/api/analyser", json=lagre_kropp(klient, p, navn, lagret_cv_id))
    assert svar.status_code == 201
    return svar.json()


def feilsvar(svar, status: int, kode: str) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": None, "detaljer": None}]}
