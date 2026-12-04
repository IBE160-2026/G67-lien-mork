"""Story 4.6: se og slette lagrede data (FR-22, FR-23, FR-24, SM-6, SM-9, AD-12, AD-13).

`GET /api/mine-data`, `DELETE /api/analyser/{id}`, `DELETE /api/cver/{id}` og
`DELETE /api/konto` gjennom hele appen i demomodus, med databasen i en fil slik at radene kan
telles direkte med `sqlite3`. Én app for modulen (bcrypt gjør hver registrering dyr).
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.lagring import apne_lagring
from app.adapters.testsett import Testpar, Testsett
from app.api.avhengigheter import OKT_COOKIE
from app.config import Innstillinger, les_innstillinger
from app.main import lag_app

PASSORD = "hemmelig-passord-42"
TABELLER = ("analyse", "lagret_cv")


@pytest.fixture(scope="module")
def par() -> dict[str, Testpar]:
    return {p.id: p for p in Testsett().alle_testpar()}


class Ruter:
    def __init__(self, fil: Path, innstillinger: Innstillinger) -> None:
        self.fil = fil
        self.app = lag_app(innstillinger, lagring=apne_lagring(fil, innstillinger.encryption_key, ny_fil=True))
        self._teller = 0

    def ny_klient(self, innlogget: bool = True) -> TestClient:
        klient = TestClient(self.app, raise_server_exceptions=False)
        if innlogget:
            self._teller += 1
            epost = f"minedata{self._teller}@eksempel.no"
            assert klient.post("/api/konto", json={"epost": epost, "passord": PASSORD, "samtykke": True}).status_code == 201
            assert klient.post("/api/konto/logg-inn", json={"epost": epost, "passord": PASSORD}).status_code == 200
        return klient

    def antall(self, tabell: str, konto_id: str) -> int:
        kolonne = "id" if tabell == "konto" else "konto_id"
        with closing(sqlite3.connect(self.fil)) as db:
            (antall,) = db.execute(f"SELECT COUNT(*) FROM {tabell} WHERE {kolonne} = ?", (konto_id,)).fetchone()
        return antall

    def rader(self, konto_id: str) -> dict[str, int]:
        return {t: self.antall(t, konto_id) for t in (*TABELLER, "konto")}


@pytest.fixture(scope="module")
def ruter(tmp_path_factory: pytest.TempPathFactory):
    mappe = tmp_path_factory.mktemp("mine-data")
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=mappe / "finnes-ikke.env")
    ruter = Ruter(mappe / "demo.db", innstillinger)
    yield ruter
    ruter.app.state.lagring.lukk()


def _konto_id(klient: TestClient) -> str:
    return klient.get("/api/konto/meg").json()["konto"]["id"]


def _lagre(klient: TestClient, p: Testpar, navn: str, lagret_cv_id: str | None = None) -> dict:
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
    svar = klient.post("/api/analyser", json=kropp)
    assert svar.status_code == 201
    return svar.json()


def _feilsvar(svar, status: int, kode: str) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": None, "detaljer": None}]}


def _set_cookie(svar) -> dict[str, str]:
    (hode,) = svar.headers.get_list("set-cookie")
    forste, *resten = [d.strip() for d in hode.split(";")]
    flagg = {"_navn": forste.partition("=")[0]}
    for del_ in resten:
        navn, _, verdi = del_.partition("=")
        flagg[navn.lower()] = verdi
    return flagg


def test_uten_innlogging_gir_ikke_innlogget(ruter):
    utlogget = ruter.ny_klient(innlogget=False)
    _feilsvar(utlogget.get("/api/mine-data"), 401, "IKKE_INNLOGGET")
    _feilsvar(utlogget.delete("/api/analyser/x"), 401, "IKKE_INNLOGGET")
    _feilsvar(utlogget.delete("/api/cver/x"), 401, "IKKE_INNLOGGET")
    _feilsvar(utlogget.delete("/api/konto"), 401, "IKKE_INNLOGGET")


def test_tom_konto(ruter):
    klient = ruter.ny_klient()
    svar = klient.get("/api/mine-data")
    assert svar.status_code == 200
    data = svar.json()
    assert data["cver"] == [] and data["analyser"] == []
    assert set(data["konto"]) == {"epost", "samtykke_tid", "opprettet"}
    assert data["konto"]["epost"].startswith("minedata")
    assert svar.headers["cache-control"] == "no-store"


def test_mine_data_har_samme_antall_som_databasen(ruter, par):
    klient = ruter.ny_klient()
    konto_id = _konto_id(klient)
    forste = _lagre(klient, par["01-okonomi"], "Trainee økonomi")
    _lagre(klient, par["01-okonomi"], "Trainee økonomi igjen", lagret_cv_id=forste["lagret_cv_id"])
    _lagre(klient, par["02-informatikk"], "Summer intern")

    data = klient.get("/api/mine-data").json()
    assert len(data["analyser"]) == ruter.antall("analyse", konto_id) == 3
    assert len(data["cver"]) == ruter.antall("lagret_cv", konto_id) == 2
    assert all(set(a) == {"id", "navn", "score", "sprak", "opprettet", "lagret_cv_id"} for a in data["analyser"])
    assert all(set(c) == {"id", "sprak", "opprettet", "utdrag"} for c in data["cver"])
    # Nyeste først.
    assert [a["navn"] for a in data["analyser"]] == ["Summer intern", "Trainee økonomi igjen", "Trainee økonomi"]
    cv_tekst = {forste["lagret_cv_id"]: par["01-okonomi"].cv}
    for c in data["cver"]:
        assert len(c["utdrag"]) <= 80
        if c["id"] in cv_tekst:
            assert c["utdrag"] == cv_tekst[c["id"]][:80]
    # Passordet, passordhashen og hele CV-teksten forlater aldri tjeneren her.
    with closing(sqlite3.connect(ruter.fil)) as db:
        (passord_hash,) = db.execute("SELECT passord_hash FROM konto WHERE id = ?", (konto_id,)).fetchone()
    tekst = klient.get("/api/mine-data").text
    assert passord_hash.startswith("$2") and passord_hash not in tekst
    assert PASSORD not in tekst
    assert par["01-okonomi"].cv not in tekst


def test_slette_analyse_fjerner_bare_den_raden(ruter, par):
    klient = ruter.ny_klient()
    konto_id = _konto_id(klient)
    forste = _lagre(klient, par["01-okonomi"], "En")
    andre = _lagre(klient, par["01-okonomi"], "To", lagret_cv_id=forste["lagret_cv_id"])
    for_ = ruter.rader(konto_id)

    svar = klient.delete(f"/api/analyser/{forste['id']}")
    assert svar.status_code == 204
    assert svar.content == b""
    assert ruter.rader(konto_id) == for_ | {"analyse": for_["analyse"] - 1}
    assert [a["id"] for a in klient.get("/api/mine-data").json()["analyser"]] == [andre["id"]]
    assert [a["id"] for a in klient.get("/api/analyser").json()] == [andre["id"]]
    _feilsvar(klient.get(f"/api/analyser/{forste['id']}"), 404, "IKKE_FUNNET")
    # Andre gang finnes den ikke.
    _feilsvar(klient.delete(f"/api/analyser/{forste['id']}"), 404, "IKKE_FUNNET")


def test_slette_cv_fjerner_den_og_analysene_som_bruker_den(ruter, par):
    klient = ruter.ny_klient()
    konto_id = _konto_id(klient)
    a1 = _lagre(klient, par["01-okonomi"], "En")
    _lagre(klient, par["01-okonomi"], "To", lagret_cv_id=a1["lagret_cv_id"])
    annen = _lagre(klient, par["02-informatikk"], "Tre")
    assert ruter.rader(konto_id) == {"analyse": 3, "lagret_cv": 2, "konto": 1}

    svar = klient.delete(f"/api/cver/{a1['lagret_cv_id']}")
    assert svar.status_code == 204
    assert ruter.rader(konto_id) == {"analyse": 1, "lagret_cv": 1, "konto": 1}
    data = klient.get("/api/mine-data").json()
    assert [a["id"] for a in data["analyser"]] == [annen["id"]]
    assert [c["id"] for c in data["cver"]] == [annen["lagret_cv_id"]]
    _feilsvar(klient.get(f"/api/cver/{a1['lagret_cv_id']}"), 404, "IKKE_FUNNET")


def test_andres_eller_ukjent_id_gir_ikke_funnet_og_sletter_ingenting(ruter, par):
    a = ruter.ny_klient()
    b = ruter.ny_klient()
    a_id, b_id = _konto_id(a), _konto_id(b)
    lagret = _lagre(a, par["01-okonomi"], "As analyse")
    _lagre(b, par["02-informatikk"], "Bs analyse")
    for_a, for_b = ruter.rader(a_id), ruter.rader(b_id)

    for sti in (
        f"/api/analyser/{lagret['id']}",
        "/api/analyser/finnes-ikke",
        f"/api/cver/{lagret['lagret_cv_id']}",
        "/api/cver/finnes-ikke",
    ):
        _feilsvar(b.delete(sti), 404, "IKKE_FUNNET")
    assert ruter.rader(a_id) == for_a
    assert ruter.rader(b_id) == for_b
    assert a.get(f"/api/analyser/{lagret['id']}").status_code == 200


def test_slette_konto_fjerner_alle_rader_og_gamle_cookie_gjelder_ikke(ruter, par):
    klient = ruter.ny_klient()
    annen = ruter.ny_klient()
    konto_id, annen_id = _konto_id(klient), _konto_id(annen)
    forste = _lagre(klient, par["01-okonomi"], "En")
    _lagre(klient, par["01-okonomi"], "To", lagret_cv_id=forste["lagret_cv_id"])
    _lagre(klient, par["02-informatikk"], "Tre")
    _lagre(annen, par["01-okonomi"], "Annen konto")
    for_annen = ruter.rader(annen_id)
    assert ruter.rader(konto_id) == {"analyse": 3, "lagret_cv": 2, "konto": 1}
    gammel = klient.cookies[OKT_COOKIE]

    svar = klient.delete("/api/konto")
    assert svar.status_code == 204
    assert svar.content == b""
    flagg = _set_cookie(svar)
    assert flagg["_navn"] == OKT_COOKIE
    assert flagg["max-age"] == "0"
    assert flagg["path"] == "/"
    assert "httponly" in flagg
    assert flagg["samesite"].lower() == "strict"
    assert OKT_COOKIE not in klient.cookies

    # Ingen rader med kontoens id finnes i noen tabell (SM-6); den andre kontoen er urørt.
    assert ruter.rader(konto_id) == {"analyse": 0, "lagret_cv": 0, "konto": 0}
    assert ruter.rader(annen_id) == for_annen

    gjenbrukt = ruter.ny_klient(innlogget=False)
    gjenbrukt.cookies.set(OKT_COOKIE, gammel)
    _feilsvar(gjenbrukt.get("/api/konto/meg"), 401, "IKKE_INNLOGGET")
    _feilsvar(gjenbrukt.get("/api/mine-data"), 401, "IKKE_INNLOGGET")
    _feilsvar(gjenbrukt.delete("/api/konto"), 401, "IKKE_INNLOGGET")


def test_slette_konto_med_tom_konto(ruter):
    klient = ruter.ny_klient()
    konto_id = _konto_id(klient)
    assert klient.delete("/api/konto").status_code == 204
    assert ruter.rader(konto_id) == {"analyse": 0, "lagret_cv": 0, "konto": 0}


def test_sletting_logger_bare_id(ruter, par, caplog):
    klient = ruter.ny_klient()
    p = par["01-okonomi"]
    lagret = _lagre(klient, p, "Hemmelig navn på analysen")
    with caplog.at_level("INFO", logger="seksti_sju"):
        assert klient.delete(f"/api/analyser/{lagret['id']}").status_code == 204
        assert klient.delete("/api/konto").status_code == 204
    logg = caplog.text
    assert lagret["id"] in logg
    assert "Hemmelig navn" not in logg
    assert "minedata" not in logg
    forste_linje = p.cv.strip().splitlines()[0]
    assert forste_linje not in logg


def test_cv_som_ikke_kan_dekrypteres_vises_uten_utdrag_og_kan_slettes(ruter, par, caplog):
    klient = ruter.ny_klient()
    lagret = _lagre(klient, par["01-okonomi"], "Hel")
    cv_id = lagret["lagret_cv_id"]
    with closing(sqlite3.connect(ruter.fil)) as db, db:
        db.execute("UPDATE lagret_cv SET cv_kryptert = ? WHERE id = ?", ("ikke-et-token", cv_id))

    with caplog.at_level(logging.WARNING):
        svar = klient.get("/api/mine-data")
    assert svar.status_code == 200
    cver = svar.json()["cver"]
    assert [(c["id"], c["utdrag"]) for c in cver] == [(cv_id, "")]
    meldinger = [r.getMessage() for r in caplog.records if r.name.startswith("seksti_sju")]
    assert any(cv_id in m for m in meldinger)
    forste_linje = par["01-okonomi"].cv.strip().splitlines()[0]
    assert not any(forste_linje in m or "ikke-et-token" in m for m in meldinger)

    assert klient.delete(f"/api/cver/{cv_id}").status_code == 204
    assert klient.get("/api/mine-data").json()["cver"] == []
