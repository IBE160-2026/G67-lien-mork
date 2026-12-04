"""Story 4.8: demokonto med historikk (FR-27, AD-14).

Appen bygges i demomodus uten `lagring`-argument, med databasen i en midlertidig fil, slik
`lag_app` gjør ved oppstart. Én app for hele modulen (bcrypt gjør hver registrering dyr).
Modulen er merket `demokonto`, så seedingen kjører (conftest hopper ellers over den).
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main
from app.adapters.lagring import apne_lagring
from app.adapters.testsett import Testpar, Testsett
from app.config import DEMO_EPOST, DEMO_PASSORD, OppstartFeil, les_innstillinger
from app.core.tekst import kanoniser
from app.main import lag_app
from app.services import historikk as historikk_modul
from app.services.historikk import DEMO_RUNDE2_TESTPAR, DEMO_RUNDE2_TILLEGG
from tests.conftest import BYGG_LAGRING_PA_FIL

pytestmark = pytest.mark.demokonto


def _bygg_demo_app(katalog: Path) -> FastAPI:
    innstillinger = replace(
        les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=katalog / "finnes-ikke.env"),
        database_fil=katalog / "demo.db",
    )
    # Den ekte byggeren (fil på disk) og den ekte seedingen, uansett rekkefølgen på fiksturene.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(main, "_bygg_lagring", BYGG_LAGRING_PA_FIL)
        mp.setattr(main, "seed_demokonto", historikk_modul.seed_demokonto)
        return lag_app(innstillinger)


@pytest.fixture(scope="module")
def testpar() -> list[Testpar]:
    return sorted(Testsett().alle_testpar(), key=lambda p: p.id)


@pytest.fixture(scope="module")
def demo_app(tmp_path_factory: pytest.TempPathFactory) -> Iterator[FastAPI]:
    app = _bygg_demo_app(tmp_path_factory.mktemp("demokonto"))
    yield app
    app.state.lagring.lukk()


@pytest.fixture(scope="module")
def demo_klient(demo_app: FastAPI) -> TestClient:
    klient = TestClient(demo_app, raise_server_exceptions=False)
    svar = klient.post("/api/konto/logg-inn", json={"epost": DEMO_EPOST, "passord": DEMO_PASSORD})
    assert svar.status_code == 200
    return klient


@pytest.fixture(scope="module")
def demo_konto_id(demo_app: FastAPI) -> str:
    return demo_app.state.konto.logg_inn(DEMO_EPOST, DEMO_PASSORD).id


def test_stillingstitlene_er_unike(testpar: list[Testpar]):
    # Testene under slår opp analysene på navn; like titler ville slått rader sammen.
    titler = [p.stillingstittel for p in testpar]
    assert len(set(titler)) == len(titler)


def test_demokontoen_kan_logge_inn(demo_klient: TestClient):
    svar = demo_klient.get("/api/konto/meg")
    assert svar.status_code == 200
    assert svar.json()["konto"]["epost"] == DEMO_EPOST


def test_en_analyse_per_testpar_og_en_andre_runde(demo_klient: TestClient, testpar: list[Testpar]):
    svar = demo_klient.get("/api/analyser")
    assert svar.status_code == 200
    navn = [rad["navn"] for rad in svar.json()]
    runde2 = next(p for p in testpar if p.id == DEMO_RUNDE2_TESTPAR)
    forventet = [p.stillingstittel for p in testpar] + [f"{runde2.stillingstittel} (runde 2)"]
    assert len(navn) == len(testpar) + 1 >= 6
    assert sorted(navn) == sorted(forventet)


def test_minst_ett_gap_gaar_igjen(demo_app: FastAPI, demo_klient: TestClient, demo_konto_id: str):
    gap = demo_app.state.historikk.tilbakevendende_gap(konto_id=demo_konto_id)
    assert gap
    assert all(g.antall >= 2 for g in gap)
    # Det samme gjennom ruten Historikk bruker.
    svar = demo_klient.get("/api/gap")
    assert svar.status_code == 200
    assert svar.json()["gap"] and all(g["antall"] >= 2 for g in svar.json()["gap"])


def test_score_er_lik_en_ny_analyse_av_samme_par(
    demo_app: FastAPI, demo_konto_id: str, testpar: list[Testpar]
):
    analyse = demo_app.state.analyse
    runde2 = next(p for p in testpar if p.id == DEMO_RUNDE2_TESTPAR)
    forventet = {
        p.stillingstittel: analyse.analyser(
            cv=kanoniser(p.cv), annonse=kanoniser(p.annonse), klient_id="test"
        ).score
        for p in testpar
    }
    forventet[f"{runde2.stillingstittel} (runde 2)"] = analyse.analyser(
        cv=kanoniser(f"{kanoniser(runde2.cv)}\n\n{DEMO_RUNDE2_TILLEGG}"),
        annonse=kanoniser(runde2.annonse),
        klient_id="test",
    ).score
    lagret = {a.navn: a.score for a in demo_app.state.historikk.analyser(konto_id=demo_konto_id)}
    assert lagret == forventet


def test_trinn2_er_lagret_naar_foresla_svaret_finnes(
    demo_app: FastAPI, demo_konto_id: str, testpar: list[Testpar]
):
    historikk = demo_app.state.historikk
    runde2_navn = f"{next(p for p in testpar if p.id == DEMO_RUNDE2_TESTPAR).stillingstittel} (runde 2)"
    for rad in historikk.analyser(konto_id=demo_konto_id):
        bilde = historikk.analyse(konto_id=demo_konto_id, analyse_id=rad.id)
        if rad.navn == runde2_navn:
            # Den endrede CV-en har ikke ferdiginnspilt trinn 2.
            assert bilde.trinn2 is None
        else:
            assert bilde.trinn2 is not None
            assert bilde.trinn2["skrivemodus"] == "foresla"
            assert bilde.trinn2["sprak"] == bilde.sprak


def test_hver_analyse_kan_aapnes_med_forslag(demo_klient: TestClient, testpar: list[Testpar]):
    runde2_navn = f"{next(p for p in testpar if p.id == DEMO_RUNDE2_TESTPAR).stillingstittel} (runde 2)"
    rader = demo_klient.get("/api/analyser").json()
    assert len(rader) == len(testpar) + 1
    for rad in rader:
        svar = demo_klient.get(f"/api/analyser/{rad['id']}")
        assert svar.status_code == 200
        if rad["navn"] != runde2_navn:
            trinn2 = svar.json()["trinn2"]
            assert trinn2["skrivemodus"] == "foresla"
            assert trinn2["forslag"]


def test_seedingen_logger_ikke_innhold(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, testpar: list[Testpar]
):
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="seksti_sju")
    app = _bygg_demo_app(tmp_path)
    try:
        logg = "\n".join(r.getMessage() for r in caplog.records)
        assert "demokonto=" in logg  # seedingen logget faktisk noe
        assert DEMO_EPOST not in logg
        cv_setning = next(
            linje.strip() for linje in kanoniser(testpar[0].cv).splitlines() if len(linje.strip()) > 40
        )
        forbudt = [cv_setning, DEMO_RUNDE2_TILLEGG, *(p.stillingstittel for p in testpar)]
        assert [t for t in forbudt if t in logg] == []
    finally:
        app.state.lagring.lukk()


def test_registrering_virker_i_demomodus(demo_app: FastAPI):
    klient = TestClient(demo_app, raise_server_exceptions=False)
    svar = klient.post(
        "/api/konto", json={"epost": "sensor@eksempel.no", "passord": "hemmelig-42", "samtykke": True}
    )
    assert svar.status_code == 201
    assert klient.post(
        "/api/konto/logg-inn", json={"epost": "sensor@eksempel.no", "passord": "hemmelig-42"}
    ).status_code == 200
    assert klient.get("/api/analyser").json() == []


def test_ingen_demokonto_i_normal_modus(tom_env_fil: Path):
    miljo = {
        "DEMO_MODE": "false",
        "ANTHROPIC_API_KEY": "sk-test-ikke-ekte",
        "ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
        "JWT_SECRET": "x" * 40,
    }
    app = lag_app(les_innstillinger(miljo=miljo, env_fil=tom_env_fil))
    assert app.state.lagring.antall_kontoer() == 0
    svar = TestClient(app, raise_server_exceptions=False).post(
        "/api/konto/logg-inn", json={"epost": DEMO_EPOST, "passord": DEMO_PASSORD}
    )
    assert svar.status_code == 401


def test_ingen_demokonto_naar_testen_gir_egen_lagring(demo_innstillinger):
    lagring = apne_lagring(None, demo_innstillinger.encryption_key, ny_fil=False)
    app = lag_app(demo_innstillinger, lagring=lagring)
    assert app.state.lagring.antall_kontoer() == 0


def test_feil_i_seedingen_stopper_oppstarten(
    demo_innstillinger, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    def feiler(**_: object) -> str:
        raise ValueError("hemmelig innhold fra CV-en")

    monkeypatch.setattr(main, "seed_demokonto", feiler)
    with pytest.raises(OppstartFeil) as info:
        lag_app(demo_innstillinger)
    assert "demokontoen" in str(info.value)
    assert "hemmelig" not in str(info.value)
    logg = "\n".join(r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR)
    assert "ValueError" in logg
    assert "hemmelig" not in caplog.text


def test_feil_ved_lukking_skjuler_ikke_oppstartfeilen(
    demo_innstillinger, monkeypatch: pytest.MonkeyPatch
):
    def feiler(**_: object) -> str:
        raise ValueError("seeding feilet")

    def lukk_feiler(self: object) -> None:
        raise RuntimeError("lukk feilet")

    monkeypatch.setattr(main, "seed_demokonto", feiler)
    monkeypatch.setattr(main.Lagring, "lukk", lukk_feiler)
    with pytest.raises(OppstartFeil):
        lag_app(demo_innstillinger)
