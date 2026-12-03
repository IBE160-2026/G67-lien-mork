"""`GET /api/demo/testpar` (AD-8): fem testpar uten fasit i demomodus, `IKKE_FUNNET` ellers."""

import pytest
from fastapi.testclient import TestClient

from app import main

from app.adapters.sprakmodell.anthropic_klient import AnthropicKlient
from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.testsett import Testsett
from app.config import OppstartFeil, les_innstillinger
from app.main import lag_app

NOKLER = {"id", "fagfelt", "stillingstittel", "sprak", "cv", "annonse"}


def test_demo_gir_fem_testpar_uten_fasit(klient: TestClient):
    svar = klient.get("/api/demo/testpar")
    assert svar.status_code == 200
    par = svar.json()
    assert [p["id"] for p in par] == [
        "01-okonomi",
        "02-informatikk",
        "03-sykepleie",
        "04-ingenior",
        "05-laerer",
    ]
    for p in par:
        assert set(p) == NOKLER
        assert p["sprak"] in {"nb", "en"}


def test_demo_tekstene_er_testsettets(klient: TestClient):
    fra_disk = {p.id: p for p in Testsett().alle_testpar()}
    for p in klient.get("/api/demo/testpar").json():
        assert p["cv"] == fra_disk[p["id"]].cv
        assert p["annonse"] == fra_disk[p["id"]].annonse


def test_normal_modus_gir_ikke_funnet(gyldig_miljo, tom_env_fil):
    innstillinger = les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil)
    svar = TestClient(lag_app(innstillinger)).get("/api/demo/testpar")
    assert svar.status_code == 404
    assert svar.json() == {"feil": [{"kode": "IKKE_FUNNET", "felt": None, "detaljer": None}]}


def test_oppsettet_velger_adaptere_etter_modus(demo_innstillinger, gyldig_miljo, tom_env_fil):
    demo_app = lag_app(demo_innstillinger)
    assert isinstance(demo_app.state.testsett, Testsett)
    assert isinstance(demo_app.state.sprakmodell, DemoKlient)

    normal = lag_app(les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil))
    assert normal.state.testsett is None
    assert isinstance(normal.state.sprakmodell, AnthropicKlient)


@pytest.mark.parametrize("innhold", [None, "tom", "odelagt"])
def test_odelagt_testsett_stopper_oppstarten(demo_innstillinger, monkeypatch, tmp_path, innhold):
    rot = tmp_path / "testsett"
    if innhold == "odelagt":
        (rot / "01-x").mkdir(parents=True)
        (rot / "01-x" / "testpar.json").write_text("{ikke json", encoding="utf-8")
    elif innhold == "tom":
        rot.mkdir()
    monkeypatch.setattr(main, "Testsett", lambda: Testsett(rot))
    with pytest.raises(OppstartFeil, match="testsett"):
        lag_app(demo_innstillinger)
