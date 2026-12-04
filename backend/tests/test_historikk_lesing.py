"""Story 4.4: historikk og gjenbruk av lagret CV (FR-20, FR-24, AD-12, AD-19).

`GET /api/analyser`, `GET /api/analyser/{id}`, `GET /api/cver` og `GET /api/cver/{id}`.
Servicen testes med lagring i minnet og en fast klokke; rutene gjennom hele appen i
demomodus med én app for modulen (bcrypt gjør hver registrering dyr).
"""

from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.lagring import Lagring, apne_lagring
from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.api.skjema import AnalyseResultat, ForbedreSvar
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services.analyse import AnalyseService
from app.services.forbedre import ForbedreService
from app.services.historikk import HistorikkService
from tests.spion import SpionPort, TellendeGrenser

KLIENT = "127.0.0.1"
PASSORD = "hemmelig-passord-42"
KONTO_A = "konto-a"
KONTO_B = "konto-b"


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def par(testsett: Testsett) -> dict[str, Testpar]:
    return {p.id: p for p in testsett.alle_testpar()}


# --- Service ---------------------------------------------------------------------------------


class Oppsett:
    def __init__(self, innstillinger: Innstillinger, testsett: Testsett) -> None:
        self.port = SpionPort(indre=DemoKlient(testsett))
        self.analyse = AnalyseService(self.port, TellendeGrenser(), innstillinger, PROMPT_VERSJON)
        self.lagring: Lagring = apne_lagring(None, innstillinger.encryption_key, ny_fil=False)
        for konto_id in (KONTO_A, KONTO_B):
            self.lagring.opprett_konto(
                konto_id=konto_id,
                epost=f"{konto_id}@eksempel.no",
                passord_hash="x",
                samtykke_tid="2026-12-03T00:00:00+00:00",
                opprettet="2026-12-03T00:00:00+00:00",
            )
        self.tid = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
        self.service = HistorikkService(self.analyse, self.lagring, klokke=lambda: self.tid)

    def lagre(self, p: Testpar, konto_id: str = KONTO_A, **endringer):
        resultat = self.analyse.analyser(cv=p.cv, annonse=p.annonse, klient_id=KLIENT)
        felter = {
            "konto_id": konto_id,
            "navn": resultat.stillingstittel,
            "cv": p.cv,
            "annonse": p.annonse,
            "nokkelord": [n.tekst for n in resultat.nokkelord],
            "nokkelord_token": resultat.nokkelord_token,
        }
        felter.update(endringer)
        lagret = self.service.lagre(**felter)
        self.tid += timedelta(minutes=1)
        return lagret, resultat


@pytest.fixture
def oppsett(demo_innstillinger: Innstillinger, testsett: Testsett) -> Oppsett:
    return Oppsett(demo_innstillinger, testsett)


def _feil(funksjon) -> AppFeil:
    with pytest.raises(AppFeil) as info:
        funksjon()
    return info.value


def test_oyeblikksbildet_har_trinn2_slik_det_ble_lagret(oppsett, par, testsett):
    okonomi = par["01-okonomi"]
    resultat = oppsett.analyse.analyser(cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT)
    forbedre = ForbedreService(oppsett.analyse, DemoKlient(testsett), TellendeGrenser())
    svar = forbedre.forbedre(
        cv=okonomi.cv,
        annonse=okonomi.annonse,
        nokkelord=[n.tekst for n in resultat.nokkelord],
        nokkelord_token=resultat.nokkelord_token,
        skrivemodus="skriv_om",
        klient_id=KLIENT,
    )
    trinn2 = json.loads(json.dumps(asdict(svar)))
    lagret, _ = oppsett.lagre(okonomi, trinn2=trinn2)

    bilde = oppsett.service.analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    assert bilde.trinn2 == trinn2
    ForbedreSvar.model_validate(bilde.trinn2)


class _Rad:
    def __init__(self, resultat: str, trinn2: str | None = None) -> None:
        self.id, self.navn, self.score, self.sprak = "a-1", "Navn", 50, "nb"
        self.opprettet, self.lagret_cv_id = "2026-12-03T12:00:00+00:00", "cv-1"
        self.resultat, self.trinn2 = resultat, trinn2


class _OdelagtLager:
    def __init__(self, rad: _Rad) -> None:
        self.rad = rad

    def hent_analyse(self, *, konto_id: str, analyse_id: str) -> _Rad:
        return self.rad


@pytest.mark.parametrize(
    ("resultat", "trinn2"),
    [("ikke json", None), ("[1, 2]", None), ("{}", "ikke json"), ("{}", "\"tekst\"")],
)
def test_odelagt_oyeblikksbilde_gir_intern_feil(oppsett, resultat, trinn2):
    service = HistorikkService(oppsett.analyse, _OdelagtLager(_Rad(resultat, trinn2)))  # type: ignore[arg-type]
    assert _feil(lambda: service.analyse(konto_id=KONTO_A, analyse_id="a-1")).kode is Feilkode.INTERN_FEIL


def test_tom_historikk(oppsett):
    assert oppsett.service.analyser(konto_id=KONTO_A) == []
    assert oppsett.service.cver(konto_id=KONTO_A) == []


def test_listen_er_nyeste_foerst_og_bare_egne(oppsett, par):
    eldst, _ = oppsett.lagre(par["01-okonomi"], navn="Første")
    nyest, _ = oppsett.lagre(par["02-informatikk"], navn="Andre")
    oppsett.lagre(par["03-sykepleie"], konto_id=KONTO_B, navn="Bs")

    liste = oppsett.service.analyser(konto_id=KONTO_A)
    assert [a.id for a in liste] == [nyest.id, eldst.id]
    assert [(a.navn, a.sprak) for a in liste] == [("Andre", "en"), ("Første", "nb")]
    assert liste[1].opprettet == "2026-12-03T12:00:00+00:00"
    assert liste[0].lagret_cv_id == nyest.lagret_cv_id
    assert [a.navn for a in oppsett.service.analyser(konto_id=KONTO_B)] == ["Bs"]


def test_oyeblikksbildet_er_det_som_ble_lagret(oppsett, par):
    okonomi = par["01-okonomi"]
    lagret, resultat = oppsett.lagre(okonomi, navn="Trainee økonomi")
    antall_kall = len(oppsett.port.kall)

    bilde = oppsett.service.analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    # Ingenting regnes på nytt ved lesing.
    assert len(oppsett.port.kall) == antall_kall
    forventet = json.loads(json.dumps(asdict(resultat)))
    forventet["nokkelord_gjenbrukt"] = True
    assert bilde.resultat == forventet
    assert (bilde.id, bilde.navn, bilde.sprak, bilde.trinn2, bilde.lagret_cv_id) == (
        lagret.id,
        "Trainee økonomi",
        "nb",
        None,
        lagret.lagret_cv_id,
    )
    assert oppsett.service.analyser(konto_id=KONTO_A)[0].score == resultat.score


def test_cv_er_lagret_tekst_og_listen_har_ingen_tekst(oppsett, par):
    okonomi = par["01-okonomi"]
    lagret, _ = oppsett.lagre(okonomi)
    # Samme CV en gang til gjenbruker raden.
    oppsett.lagre(okonomi, lagret_cv_id=lagret.lagret_cv_id)

    cver = oppsett.service.cver(konto_id=KONTO_A)
    assert len(cver) == 1
    assert asdict(cver[0]).keys() == {"id", "sprak", "opprettet"}
    cv = oppsett.service.cv(konto_id=KONTO_A, lagret_cv_id=lagret.lagret_cv_id)
    assert (cv.id, cv.cv, cv.sprak) == (lagret.lagret_cv_id, okonomi.cv, "nb")


def test_andres_eller_ukjent_id_gir_ikke_funnet(oppsett, par):
    lagret, _ = oppsett.lagre(par["01-okonomi"])
    for analyse_id in (lagret.id, "finnes-ikke"):
        assert _feil(lambda: oppsett.service.analyse(konto_id=KONTO_B, analyse_id=analyse_id)).kode is Feilkode.IKKE_FUNNET
    for cv_id in (lagret.lagret_cv_id, "finnes-ikke"):
        assert _feil(lambda: oppsett.service.cv(konto_id=KONTO_B, lagret_cv_id=cv_id)).kode is Feilkode.IKKE_FUNNET
    assert oppsett.service.analyser(konto_id=KONTO_B) == []
    assert oppsett.service.cver(konto_id=KONTO_B) == []


# --- Rutene ----------------------------------------------------------------------------------


class Ruter:
    def __init__(self, fil: Path, innstillinger: Innstillinger) -> None:
        self.fil = fil
        self.app = lag_app(innstillinger, lagring=apne_lagring(fil, innstillinger.encryption_key, ny_fil=True))
        self._teller = 0

    def ny_klient(self, innlogget: bool = True) -> TestClient:
        klient = TestClient(self.app, raise_server_exceptions=False)
        if innlogget:
            self._teller += 1
            epost = f"historikk{self._teller}@eksempel.no"
            assert klient.post("/api/konto", json={"epost": epost, "passord": PASSORD, "samtykke": True}).status_code == 201
            assert klient.post("/api/konto/logg-inn", json={"epost": epost, "passord": PASSORD}).status_code == 200
        return klient


@pytest.fixture(scope="module")
def ruter(tmp_path_factory: pytest.TempPathFactory):
    mappe = tmp_path_factory.mktemp("historikk-lesing")
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=mappe / "finnes-ikke.env")
    ruter = Ruter(mappe / "demo.db", innstillinger)
    yield ruter
    ruter.app.state.lagring.lukk()


def _lagre(klient: TestClient, p: Testpar, navn: str, trinn2: str | None = None) -> tuple[dict, dict]:
    analyse = klient.post("/api/analyse", json={"cv": p.cv, "annonse": p.annonse}).json()
    kropp = {
        "navn": navn,
        "cv": p.cv,
        "annonse": p.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
    }
    if trinn2:
        svar = klient.post(
            "/api/forbedre", json={k: v for k, v in kropp.items() if k != "navn"} | {"skrivemodus": trinn2}
        )
        assert svar.status_code == 200
        kropp["trinn2"] = svar.json()
    svar = klient.post("/api/analyser", json=kropp)
    assert svar.status_code == 201
    return svar.json(), analyse


def _feilsvar(svar, status: int, kode: str) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": None, "detaljer": None}]}


def test_uten_innlogging_gir_ikke_innlogget(ruter):
    utlogget = ruter.ny_klient(innlogget=False)
    for sti in ("/api/analyser", "/api/analyser/x", "/api/cver", "/api/cver/x"):
        _feilsvar(utlogget.get(sti), 401, "IKKE_INNLOGGET")


def test_historikk_gjennom_appen(ruter, par):
    klient = ruter.ny_klient()
    assert klient.get("/api/analyser").json() == []
    assert klient.get("/api/cver").json() == []

    forste, analyse1 = _lagre(klient, par["01-okonomi"], "Trainee økonomi", trinn2="skriv_om")
    andre, analyse2 = _lagre(klient, par["02-informatikk"], "Summer intern")

    liste = klient.get("/api/analyser")
    assert liste.status_code == 200
    rader = liste.json()
    assert [r["id"] for r in rader] == [andre["id"], forste["id"]]
    assert set(rader[0]) == {"id", "navn", "score", "sprak", "opprettet", "lagret_cv_id"}
    assert [(r["navn"], r["score"], r["sprak"]) for r in rader] == [
        ("Summer intern", analyse2["score"], "en"),
        ("Trainee økonomi", analyse1["score"], "nb"),
    ]
    assert datetime.fromisoformat(rader[0]["opprettet"]).utcoffset() == timedelta(0)

    bilde = klient.get(f"/api/analyser/{forste['id']}")
    assert bilde.status_code == 200
    data = bilde.json()
    assert set(data) == {"id", "navn", "sprak", "opprettet", "resultat", "trinn2", "lagret_cv_id"}
    AnalyseResultat.model_validate(data["resultat"])
    ForbedreSvar.model_validate(data["trinn2"])
    assert data["trinn2"]["skrivemodus"] == "skriv_om"
    # Samme score og nøkkelord som da den ble lagret.
    assert data["resultat"]["score"] == analyse1["score"]
    assert data["resultat"]["nokkelord"] == analyse1["nokkelord"]
    assert data["lagret_cv_id"] == forste["lagret_cv_id"]
    assert klient.get(f"/api/analyser/{andre['id']}").json()["trinn2"] is None

    cver = klient.get("/api/cver").json()
    # Nyeste først.
    assert [c["id"] for c in cver] == [andre["lagret_cv_id"], forste["lagret_cv_id"]]
    assert all(set(c) == {"id", "sprak", "opprettet"} for c in cver)
    cv = klient.get(f"/api/cver/{forste['lagret_cv_id']}")
    assert cv.status_code == 200
    assert cv.json() == {
        "id": forste["lagret_cv_id"],
        "sprak": "nb",
        "opprettet": rader[1]["opprettet"],
        "cv": par["01-okonomi"].cv,
    }


def test_en_konto_ser_aldri_en_annens_data(ruter, par):
    a = ruter.ny_klient()
    b = ruter.ny_klient()
    lagret, _ = _lagre(a, par["01-okonomi"], "As analyse")

    assert b.get("/api/analyser").json() == []
    assert b.get("/api/cver").json() == []
    # Samme svar for en annens id og en id som ikke finnes.
    for sti in (
        f"/api/analyser/{lagret['id']}",
        "/api/analyser/finnes-ikke",
        f"/api/cver/{lagret['lagret_cv_id']}",
        "/api/cver/finnes-ikke",
    ):
        _feilsvar(b.get(sti), 404, "IKKE_FUNNET")
    assert a.get(f"/api/analyser/{lagret['id']}").status_code == 200


def _skriv_kolonne(ruter: Ruter, analyse_id: str, kolonne: str, verdi: str) -> None:
    with closing(sqlite3.connect(ruter.fil)) as db, db:
        db.execute(f"UPDATE analyse SET {kolonne} = ? WHERE id = ?", (verdi, analyse_id))


def test_ingen_mellomlagring_av_kontoens_data(ruter, par):
    klient = ruter.ny_klient()
    lagret, _ = _lagre(klient, par["01-okonomi"], "Mellomlager")
    for sti in (
        "/api/analyser",
        f"/api/analyser/{lagret['id']}",
        "/api/cver",
        f"/api/cver/{lagret['lagret_cv_id']}",
        "/api/konto/meg",
        "/api/analyser/finnes-ikke",
    ):
        assert klient.get(sti).headers["cache-control"] == "no-store", sti
    utlogget = ruter.ny_klient(innlogget=False)
    assert utlogget.get("/api/analyser").headers["cache-control"] == "no-store"
    assert "cache-control" not in klient.get("/api/status").headers


def test_odelagt_oyeblikksbilde_gjennom_appen_gir_intern_feil(ruter, par):
    klient = ruter.ny_klient()
    lagret, _ = _lagre(klient, par["01-okonomi"], "Ødelagt")
    # Gyldig JSON, men ikke et `AnalyseResultat`.
    _skriv_kolonne(ruter, lagret["id"], "resultat_kryptert", ruter.app.state.lagring.kryptering.krypter('{"score": 1}'))
    _feilsvar(klient.get(f"/api/analyser/{lagret['id']}"), 500, "INTERN_FEIL")


def test_rad_som_ikke_kan_dekrypteres_hoppes_over_og_logges_med_id(ruter, par, caplog):
    klient = ruter.ny_klient()
    hel, _ = _lagre(klient, par["01-okonomi"], "Hel")
    odelagt, _ = _lagre(klient, par["02-informatikk"], "Hemmelig navn")
    _skriv_kolonne(ruter, odelagt["id"], "navn_kryptert", "ikke-et-token")

    with caplog.at_level(logging.WARNING):
        svar = klient.get("/api/analyser")
    assert svar.status_code == 200
    assert [r["id"] for r in svar.json()] == [hel["id"]]
    meldinger = [r.getMessage() for r in caplog.records if r.name.startswith("seksti_sju")]
    assert any(odelagt["id"] in m for m in meldinger)
    assert not any("Hemmelig" in m or "ikke-et-token" in m for m in meldinger)
