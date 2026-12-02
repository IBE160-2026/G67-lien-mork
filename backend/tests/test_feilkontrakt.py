import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.config import Innstillinger
from app.core.feilkoder import STATUS, AppFeil, Feilkode
from app.main import lag_app

FORVENTET_STATUS = {
    "TOM_TEKST": 400,
    "ANNONSE_FOR_LANG": 400,
    "PDF_UGYLDIG": 400,
    "PDF_UTEN_TEKST": 422,
    "SPRAK_ULIKT": 422,
    "SPRAK_IKKE_STOTTET": 422,
    "SPRAK_FOR_KORT": 422,
    "INGEN_NOKKELORD": 422,
    "BARE_TESTPAR": 422,
    "NOKKELORD_UGYLDIG": 400,
    "GRENSE_TIME": 429,
    "GRENSE_TRINN2": 429,
    "TIDSAVBRUDD": 504,
    "UGYLDIG_SVAR": 502,
    "SITATKONTROLL_FEILET": 502,
    "IKKE_INNLOGGET": 401,
    "FEIL_INNLOGGING": 401,
    "EPOST_I_BRUK": 409,
    "SAMTYKKE_MANGLER": 400,
    "IKKE_FUNNET": 404,
    "UGYLDIG_FORESPORSEL": 400,
    "INTERN_FEIL": 500,
}


class Inndata(BaseModel):
    cv: str
    annonse: str


@pytest.fixture
def testapp(demo_innstillinger: Innstillinger) -> FastAPI:
    app = lag_app(demo_innstillinger)

    @app.post("/api/test/validering")
    def validering(inndata: Inndata) -> dict[str, str]:
        return {"ok": "ja"}

    @app.get("/api/test/krasj")
    def krasj() -> None:
        raise RuntimeError("hemmelig")

    @app.get("/api/test/appfeil")
    def appfeil() -> None:
        raise AppFeil(Feilkode.TOM_TEKST, felt="cv")

    @app.get("/api/test/sprak")
    def sprak() -> None:
        raise AppFeil(Feilkode.SPRAK_ULIKT, detaljer={"cv": "nb", "annonse": "en"})

    return app


@pytest.fixture
def tk(testapp: FastAPI) -> TestClient:
    return TestClient(testapp, raise_server_exceptions=False)


def test_alle_koder_og_statuser():
    assert {k.value: k.status for k in Feilkode} == FORVENTET_STATUS
    assert set(STATUS) == set(Feilkode)


def test_appfeil_str_har_bare_koden():
    assert str(AppFeil(Feilkode.TOM_TEKST, felt="cv")) == "TOM_TEKST"


def test_appfeil_avviser_ukjent_felt():
    with pytest.raises(ValueError):
        AppFeil(Feilkode.TOM_TEKST, felt="noe-annet")


def test_ukjent_rute(tk: TestClient):
    svar = tk.get("/api/finnes-ikke")
    assert svar.status_code == 404
    assert svar.json() == {"feil": [{"kode": "IKKE_FUNNET", "felt": None, "detaljer": None}]}


def test_feil_metode_folger_kontrakten(tk: TestClient):
    svar = tk.post("/api/status")
    assert svar.status_code == 400
    assert svar.json()["feil"][0]["kode"] == "UGYLDIG_FORESPORSEL"
    assert "GET" in svar.headers.get("allow", "")


def test_ugyldig_json(tk: TestClient):
    hemmelig = "Jeg har ledet prosjektet HEMMELIGCV i fem år"
    svar = tk.post(
        "/api/test/validering",
        content='{"cv": "' + hemmelig + '", "annonse": ',
        headers={"content-type": "application/json"},
    )
    assert svar.status_code == 400
    kropp = svar.json()
    assert kropp["feil"]
    assert all(f["kode"] == "UGYLDIG_FORESPORSEL" for f in kropp["feil"])
    assert "HEMMELIGCV" not in svar.text


def test_valideringsfeil_ekko_aldri_verdien(tk: TestClient):
    svar = tk.post("/api/test/validering", json={"cv": 12345678, "annonse": None})
    assert svar.status_code == 400
    kropp = svar.json()
    assert {f["kode"] for f in kropp["feil"]} == {"UGYLDIG_FORESPORSEL"}
    assert {f["felt"] for f in kropp["feil"]} == {"cv", "annonse"}
    assert "12345678" not in svar.text
    assert all(f["detaljer"] is None for f in kropp["feil"])


def test_ukjent_unntak(tk: TestClient):
    svar = tk.get("/api/test/krasj")
    assert svar.status_code == 500
    assert svar.json() == {"feil": [{"kode": "INTERN_FEIL", "felt": None, "detaljer": None}]}
    assert "hemmelig" not in svar.text


def test_appfeil(tk: TestClient):
    svar = tk.get("/api/test/appfeil")
    assert svar.status_code == 400
    assert svar.json() == {"feil": [{"kode": "TOM_TEKST", "felt": "cv", "detaljer": None}]}


def test_appfeil_med_detaljer(tk: TestClient):
    svar = tk.get("/api/test/sprak")
    assert svar.status_code == 422
    assert svar.json()["feil"][0] == {
        "kode": "SPRAK_ULIKT",
        "felt": None,
        "detaljer": {"cv": "nb", "annonse": "en"},
    }
