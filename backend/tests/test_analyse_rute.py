"""`POST /api/analyse` (AD-21, AD-15, AD-18) gjennom hele appen i demomodus."""

import time

import pytest
from fastapi.testclient import TestClient

from app.adapters.sprakmodell.anthropic_klient import AnthropicKlient
from app.adapters.sprakmodell.demo_klient import DemoKlient, nokkelord_nokkel
from app.adapters.sprakmodell.port import NokkelordSvar
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services.analyse import MAKS_ANNONSE, AnalyseService
from app.services.grenser import IngenGrenser
from tests.innspilt import sjekk_analyse
from tests.spion import SpionPort, TellendeGrenser

NOKLER = {
    "cv",
    "annonse",
    "sprak",
    "stillingstittel",
    "nokkelord",
    "score",
    "fordeling",
    "gap",
    "merknader",
    "nokkelord_token",
    "nokkelord_gjenbrukt",
    "trinn2_tilgjengelig",
    "endring",
}


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def okonomi(testsett: Testsett) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == "01-okonomi")


@pytest.fixture(scope="module")
def informatikk(testsett: Testsett) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == "02-informatikk")


def _klient_med_port(innstillinger: Innstillinger, port, grenser=None) -> TestClient:
    app = lag_app(innstillinger)
    app.state.analyse = AnalyseService(
        port, grenser or IngenGrenser(), innstillinger, PROMPT_VERSJON
    )
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def spion(testsett: Testsett) -> SpionPort:
    return SpionPort(indre=DemoKlient(testsett))


@pytest.fixture
def spion_klient(demo_innstillinger: Innstillinger, spion: SpionPort) -> TestClient:
    return _klient_med_port(demo_innstillinger, spion)


def _feil(svar, status: int, kode: str, felt: str | None = None, detaljer=None) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": felt, "detaljer": detaljer}]}


def test_testpar_01(klient: TestClient, okonomi: Testpar, testsett: Testsett):
    svar = klient.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    assert svar.status_code == 200
    data = svar.json()
    assert set(data) == NOKLER
    assert data["sprak"] == "nb"
    innspilt = testsett.les_ferdiginnspilt(PROMPT_VERSJON, nokkelord_nokkel(okonomi.annonse))
    assert innspilt is not None
    assert data["stillingstittel"] == innspilt["stillingstittel"]
    sjekk_analyse(data, testsett, okonomi)
    excel = next(n for n in data["nokkelord"] if n["tekst"] == "Microsoft Excel")
    assert set(excel) == {"indeks", "tekst", "klassifisering", "sitat", "synonym", "annonse_sitat"}
    assert excel["klassifisering"] == "delvis_treff"
    assert excel["synonym"] == "Excel"
    assert {"tekst": "Excel", "uthevet": True} in excel["sitat"]["deler"]
    assert {"tekst": "Microsoft Excel", "uthevet": True} in excel["annonse_sitat"]["deler"]
    sql = next(n for n in data["nokkelord"] if n["tekst"] == "SQL")
    assert (sql["klassifisering"], sql["sitat"], sql["synonym"]) == ("ikke_funnet", None, None)
    assert data["nokkelord_gjenbrukt"] is False
    # Begge skrivemodusene er spilt inn for det uendrede testparet (story 3.2 og 3.3).
    assert data["trinn2_tilgjengelig"] is True
    assert data["endring"] is None


def test_deterministisk_og_rask(klient: TestClient, testsett: Testsett):
    # Første forespørsel kan være kald på trege maskiner; den tas ikke med i tidsmålingen.
    forste = testsett.alle_testpar()[0]
    klient.post("/api/analyse", json={"cv": forste.cv, "annonse": forste.annonse})
    for par in testsett.alle_testpar():
        svar = []
        for _ in range(2):
            start = time.perf_counter()
            r = klient.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse})
            assert time.perf_counter() - start < 2
            assert r.status_code == 200, par.id
            svar.append(r.content)
        assert svar[0] == svar[1]


def test_tekstene_kanoniseres_og_gis_tilbake(klient: TestClient, okonomi: Testpar):
    crlf = {
        "cv": "﻿" + okonomi.cv.replace("\n", "  \r\n") + "\r\n\r\n",
        "annonse": "\r\n" + okonomi.annonse.replace("\n", "\r\n"),
    }
    svar = klient.post("/api/analyse", json=crlf)
    assert svar.status_code == 200
    data = svar.json()
    assert (data["cv"], data["annonse"]) == (okonomi.cv, okonomi.annonse)
    vanlig = klient.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    assert data["score"] == vanlig.json()["score"]


def test_ulike_sprak(demo_innstillinger, spion, okonomi, informatikk):
    k = _klient_med_port(demo_innstillinger, spion)
    svar = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": informatikk.annonse})
    _feil(svar, 422, "SPRAK_ULIKT", None, {"cv": "nb", "annonse": "en"})
    assert spion.kall == []


@pytest.mark.parametrize(
    ("cv", "annonse", "status", "kode", "felt"),
    [
        ("cv", "  \n", 400, "TOM_TEKST", "annonse"),
        ("\r\n \r\n", "annonse", 400, "TOM_TEKST", "cv"),
        ("cv", "a" * (MAKS_ANNONSE + 1), 400, "ANNONSE_FOR_LANG", "annonse"),
    ],
)
def test_innholdsgrenser(spion_klient, spion, cv, annonse, status, kode, felt):
    svar = spion_klient.post("/api/analyse", json={"cv": cv, "annonse": annonse})
    _feil(svar, status, kode, felt)
    assert spion.kall == []


def test_ukjent_annonse_i_demo(klient: TestClient, okonomi: Testpar):
    annonse = okonomi.annonse + "\nVi ser frem til å høre fra deg."
    svar = klient.post("/api/analyse", json={"cv": okonomi.cv, "annonse": annonse})
    _feil(svar, 422, "BARE_TESTPAR", "annonse")


@pytest.mark.parametrize(
    "kropp",
    [
        {"cv": "x"},
        {"annonse": "x"},
        {"cv": 1, "annonse": "x"},
        {"cv": "x", "annonse": "x", "nokkelord": "ikke en liste"},
        {"cv": "x", "annonse": "x", "testpar_id": "01-okonomi"},
        {"cv": "x", "annonse": "x", "score": 100},
    ],
)
def test_ugyldig_foresporsel(klient: TestClient, kropp):
    svar = klient.post("/api/analyse", json=kropp)
    assert svar.status_code == 400
    assert all(f["kode"] == "UGYLDIG_FORESPORSEL" for f in svar.json()["feil"])


def test_gjenbruk_forfalsket_liste_og_soppeltoken(spion_klient, spion, okonomi):
    forste = spion_klient.post(
        "/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse}
    ).json()
    liste = [n["tekst"] for n in forste["nokkelord"]]
    assert len(spion.kall) == 1

    gjenbruk = spion_klient.post(
        "/api/analyse",
        json={
            "cv": okonomi.cv,
            "annonse": okonomi.annonse,
            "nokkelord": liste,
            "nokkelord_token": forste["nokkelord_token"],
        },
    ).json()
    assert gjenbruk["nokkelord_gjenbrukt"] is True
    assert len(spion.kall) == 1

    forfalsket = [*liste]
    forfalsket[0] = "Microsoft Word"
    svar = spion_klient.post(
        "/api/analyse",
        json={
            "cv": okonomi.cv,
            "annonse": okonomi.annonse,
            "nokkelord": forfalsket,
            "nokkelord_token": forste["nokkelord_token"],
        },
    ).json()
    assert svar["nokkelord_gjenbrukt"] is False
    assert svar["nokkelord"][0]["tekst"] == liste[0] != "Microsoft Word"
    assert len(spion.kall) == 2

    soppel = spion_klient.post(
        "/api/analyse",
        json={
            "cv": okonomi.cv,
            "annonse": okonomi.annonse,
            "nokkelord": liste,
            "nokkelord_token": "abc",
        },
    )
    assert soppel.status_code == 200
    assert soppel.json()["nokkelord_gjenbrukt"] is False
    assert len(spion.kall) == 3


def test_forrige_cv_gir_endring(klient: TestClient, okonomi: Testpar):
    forste = klient.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    forste = forste.json()
    sql = next(n["indeks"] for n in forste["nokkelord"] if n["tekst"] == "SQL")
    svar = klient.post(
        "/api/analyse",
        json={
            "cv": okonomi.cv + "\r\nJeg har tatt et kurs i SQL.",
            "annonse": okonomi.annonse,
            "nokkelord": [n["tekst"] for n in forste["nokkelord"]],
            "nokkelord_token": forste["nokkelord_token"],
            "forrige_cv": okonomi.cv.replace("\n", "\r\n"),
        },
    )
    assert svar.status_code == 200
    data = svar.json()
    assert data["nokkelord_gjenbrukt"] is True
    endring = data["endring"]
    assert endring["forrige_score"] == forste["score"] < endring["ny_score"] == data["score"]
    assert endring["endrede"] == [{"indeks": sql, "fra": "ikke_funnet", "til": "treff"}]


def test_fa_nokkelord(demo_innstillinger, okonomi):
    port = SpionPort(
        NokkelordSvar(stillingstittel="T", nokkelord=["regnskap", "Excel", "SQL", "a", "b"])
    )
    k = _klient_med_port(demo_innstillinger, port)
    svar = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    assert svar.status_code == 200
    assert svar.json()["merknader"] == ["FA_NOKKELORD"]


def test_ingen_nokkelord(demo_innstillinger, okonomi):
    k = _klient_med_port(
        demo_innstillinger, SpionPort(NokkelordSvar(stillingstittel="T", nokkelord=[]))
    )
    svar = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    _feil(svar, 422, "INGEN_NOKKELORD", "annonse")


def test_nytt_forsok_og_tidsavbrudd(demo_innstillinger, testsett, okonomi):
    kropp = {"cv": okonomi.cv, "annonse": okonomi.annonse}

    port = SpionPort(indre=DemoKlient(testsett), feil=[AppFeil(Feilkode.UGYLDIG_SVAR)])
    svar = _klient_med_port(demo_innstillinger, port).post("/api/analyse", json=kropp)
    assert svar.status_code == 200
    assert len(port.kall) == 2

    port = SpionPort(feil=[AppFeil(Feilkode.UGYLDIG_SVAR)] * 2)
    svar = _klient_med_port(demo_innstillinger, port).post("/api/analyse", json=kropp)
    _feil(svar, 502, "UGYLDIG_SVAR")
    assert len(port.kall) == 2

    port = SpionPort(feil=[AppFeil(Feilkode.TIDSAVBRUDD)] * 2)
    svar = _klient_med_port(demo_innstillinger, port).post("/api/analyse", json=kropp)
    _feil(svar, 504, "TIDSAVBRUDD")
    assert len(port.kall) == 1


def test_klient_id_er_klientens_adresse(demo_innstillinger, testsett, okonomi):
    grenser = TellendeGrenser()
    k = _klient_med_port(demo_innstillinger, SpionPort(indre=DemoKlient(testsett)), grenser)
    k.post(
        "/api/analyse",
        json={"cv": okonomi.cv, "annonse": okonomi.annonse},
        headers={"X-Forwarded-For": "1.2.3.4"},
    )
    assert grenser.kall == ["testclient"]


def test_porten_far_bare_annonsen_gjennom_ruten(spion_klient, spion, okonomi):
    spion_klient.post(
        "/api/analyse",
        json={"cv": okonomi.cv, "annonse": okonomi.annonse, "forrige_cv": okonomi.cv},
    )
    assert spion.kall == [((okonomi.annonse,), {})]


def test_normal_modus_bruker_anthropic_klient(
    gyldig_miljo, tom_env_fil, okonomi, testsett, monkeypatch, klient
):
    """Normal modus bygger `AnthropicKlient`; her med en stubb, så ingen nettverkskall gjøres."""
    import app.main as main_modul

    fasit = DemoKlient(testsett).hent_nokkelord(okonomi.annonse)

    class StubbKlient(AnthropicKlient):
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs
            self.kall: list[str] = []

        def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
            self.kall.append(annonse)
            return fasit

    monkeypatch.setattr(main_modul, "AnthropicKlient", StubbKlient)
    innstillinger = les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil)
    app = lag_app(innstillinger)
    assert isinstance(app.state.sprakmodell, StubbKlient)
    assert app.state.sprakmodell.kwargs == {
        "api_key": gyldig_miljo["ANTHROPIC_API_KEY"],
        "modell": innstillinger.modell,
    }
    k = TestClient(app, raise_server_exceptions=False)

    status = k.get("/api/status").json()
    assert status["demomodus"] is False
    assert status["prompt_versjon"] == PROMPT_VERSJON == "6"

    svar = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    assert svar.status_code == 200
    demo = klient.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse})
    assert svar.json()["score"] == demo.json()["score"]
    assert svar.json()["trinn2_tilgjengelig"] is True
    assert app.state.sprakmodell.kall == [okonomi.annonse]


def test_normal_modus_bygger_ekte_anthropic_klient(gyldig_miljo, tom_env_fil):
    """Uten stubb er porten en `AnthropicKlient` (klienten lages, men ingen kall gjøres)."""
    app = lag_app(les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil))
    assert type(app.state.sprakmodell) is AnthropicKlient


def test_openapi_har_analysekontrakten(klient: TestClient):
    skjema = klient.get("/openapi.json").json()
    assert "/api/analyse" in skjema["paths"]
    komponenter = skjema["components"]["schemas"]
    assert set(komponenter["AnalyseResultat"]["properties"]) == NOKLER
    assert "AnalyseForesporsel" in komponenter
