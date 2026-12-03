"""`POST /api/forbedre` (AD-20, AD-11, AD-15) gjennom hele appen i demomodus.

Svarene er de ferdiginnspilte svarene fra Claude for Foreslå (story 3.2) og Skriv om (story 3.3);
ingen nettverkskall.
"""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from app.adapters.sprakmodell.port import MAKS_FORSLAG
from app.adapters.testsett import Testpar, Testsett
from app.core.sitatkontroll import sitat_i_cv

IDER = ["01-okonomi", "02-informatikk", "03-sykepleie", "04-ingenior", "05-laerer"]


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


def _par(testsett: Testsett, testpar_id: str) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == testpar_id)


def _analyse(klient: TestClient, par: Testpar) -> dict:
    svar = klient.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse})
    assert svar.status_code == 200
    return svar.json()


def _kropp(par: Testpar, analyse: dict, **endringer) -> dict:
    kropp = {
        "cv": par.cv,
        "annonse": par.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
        "skrivemodus": "foresla",
    }
    kropp.update(endringer)
    return kropp


def _feil(svar, status: int, kode: str, felt: str | None = None) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": felt, "detaljer": None}]}


def _sitattekst(sitat: dict) -> str:
    return "".join(d["tekst"] for d in sitat["deler"])


@pytest.mark.parametrize("testpar_id", IDER)
def test_innspilt_foresla_for_hvert_testpar(klient: TestClient, testsett: Testsett, testpar_id):
    par = _par(testsett, testpar_id)
    analyse = _analyse(klient, par)
    assert analyse["trinn2_tilgjengelig"] is True

    svar = klient.post("/api/forbedre", json=_kropp(par, analyse))
    assert svar.status_code == 200
    data = svar.json()
    assert data["skrivemodus"] == "foresla"
    assert data["sprak"] == par.sprak == analyse["sprak"]
    assert data["omskrivinger"] == [] and data["brevutkast"] is None

    klassifisering = {n["indeks"]: n["klassifisering"] for n in analyse["nokkelord"]}
    forslag = data["forslag"]
    assert 1 <= len(forslag) <= MAKS_FORSLAG
    for f in forslag:
        assert klassifisering[f["nokkelord_indeks"]] in ("treff", "delvis_treff")
        assert f["rad"].strip()
        assert sitat_i_cv(_sitattekst(f["sitat"]), par.cv)

    # Spørsmål for hvert nøkkelord som er Ikke funnet, uten tekst fra modellen.
    assert data["sporsmal"] == [
        {"type": "sporsmal", "nokkelord_indeks": i} for i in analyse["gap"]
    ]

    disposisjon = data["brevdisposisjon"]
    assert set(disposisjon) == {"innledning", "motivasjon", "relevant_erfaring", "avslutning"}
    assert disposisjon["relevant_erfaring"]
    for punkt in disposisjon["relevant_erfaring"]:
        assert punkt["setninger"] and punkt["sitater"]
        assert all(sitat_i_cv(_sitattekst(s), par.cv) for s in punkt["sitater"])


def test_samme_svar_hver_gang(klient: TestClient, testsett: Testsett):
    par = _par(testsett, "02-informatikk")
    kropp = _kropp(par, _analyse(klient, par))
    assert klient.post("/api/forbedre", json=kropp).json() == klient.post(
        "/api/forbedre", json=kropp
    ).json()


def test_crlf_gir_samme_svar(klient: TestClient, testsett: Testsett):
    """API-et kanoniserer tekstene før fingeravtrykket (AD-18)."""
    par = _par(testsett, "01-okonomi")
    analyse = _analyse(klient, par)
    lf = klient.post("/api/forbedre", json=_kropp(par, analyse))
    crlf = klient.post(
        "/api/forbedre",
        json=_kropp(
            par, analyse, cv=par.cv.replace("\n", "\r\n"), annonse=par.annonse.replace("\n", "\r\n")
        ),
    )
    assert crlf.status_code == 200
    assert crlf.json() == lf.json()


@pytest.mark.parametrize(
    "endring",
    [
        {"nokkelord_token": "ugyldig"},
        {"nokkelord_token": None},
        {"nokkelord": None},
        {"nokkelord": ["Excel"]},
    ],
    ids=["ugyldig-token", "uten-token", "uten-nokkelord", "endret-liste"],
)
def test_ugyldig_token_gir_nokkelord_ugyldig(klient: TestClient, testsett: Testsett, endring):
    par = _par(testsett, "01-okonomi")
    kropp = _kropp(par, _analyse(klient, par), **endring)
    kropp = {k: v for k, v in kropp.items() if v is not None}
    _feil(klient.post("/api/forbedre", json=kropp), 400, "NOKKELORD_UGYLDIG")


@pytest.mark.parametrize(
    "ekstra",
    [
        {"klassifisering": ["treff"]},
        {"score": 100},
        {"sitater": ["Dette står ikke i CV-en"]},
        {"testpar_id": "01-okonomi"},
    ],
    ids=["klassifisering", "score", "sitater", "testpar-id"],
)
def test_ukjente_felter_avvises(klient: TestClient, testsett: Testsett, ekstra):
    par = _par(testsett, "01-okonomi")
    kropp = _kropp(par, _analyse(klient, par)) | ekstra
    _feil(klient.post("/api/forbedre", json=kropp), 400, "UGYLDIG_FORESPORSEL")


@pytest.mark.parametrize("skrivemodus", ["tone", "", None])
def test_ugyldig_skrivemodus(klient: TestClient, testsett: Testsett, skrivemodus):
    par = _par(testsett, "01-okonomi")
    kropp = _kropp(par, _analyse(klient, par), skrivemodus=skrivemodus)
    _feil(klient.post("/api/forbedre", json=kropp), 400, "UGYLDIG_FORESPORSEL")


@pytest.mark.parametrize("testpar_id", IDER)
def test_innspilt_skriv_om_for_hvert_testpar(klient: TestClient, testsett: Testsett, testpar_id):
    """Story 3.3: omskrivinger med sitatet de erstatter, og et brevutkast med sitater per avsnitt."""
    par = _par(testsett, testpar_id)
    analyse = _analyse(klient, par)
    assert analyse["trinn2_tilgjengelig"] is True

    svar = klient.post("/api/forbedre", json=_kropp(par, analyse, skrivemodus="skriv_om"))
    assert svar.status_code == 200
    data = svar.json()
    assert data["skrivemodus"] == "skriv_om"
    assert data["sprak"] == par.sprak
    assert data["forslag"] == [] and data["brevdisposisjon"] is None

    klassifisering = {n["indeks"]: n["klassifisering"] for n in analyse["nokkelord"]}
    ikke_funnet = [n["tekst"].lower() for n in analyse["nokkelord"] if n["indeks"] in analyse["gap"]]
    omskrivinger = data["omskrivinger"]
    assert 1 <= len(omskrivinger) <= MAKS_FORSLAG
    for o in omskrivinger:
        assert klassifisering[o["nokkelord_indeks"]] in ("treff", "delvis_treff")
        assert o["omskrevet"].strip()
        assert sitat_i_cv(_sitattekst(o["sitat"]), par.cv)

    assert data["sporsmal"] == [
        {"type": "sporsmal", "nokkelord_indeks": i} for i in analyse["gap"]
    ]

    avsnitt = data["brevutkast"]["avsnitt"]
    assert len(avsnitt) >= 3
    for a in avsnitt:
        assert a["setninger"] and a["sitater"]
        assert all(sitat_i_cv(_sitattekst(s), par.cv) for s in a["sitater"])
        for s in a["setninger"]:
            assert s["tekst"].strip()
            markert = s["markert_nokkelord"]
            assert markert is None or markert.lower() in ikke_funnet


def test_endret_cv_gir_bare_testpar(klient: TestClient, testsett: Testsett):
    """Demomodus: trinn 2 bare for uendret CV (FR-26)."""
    par = _par(testsett, "01-okonomi")
    cv = par.cv + "\nErfaring med budsjettering i linjeforeningen."
    analyse = klient.post("/api/analyse", json={"cv": cv, "annonse": par.annonse}).json()
    assert analyse["trinn2_tilgjengelig"] is False
    _feil(klient.post("/api/forbedre", json=_kropp(par, analyse, cv=cv)), 422, "BARE_TESTPAR")


def test_tom_cv_gir_tom_tekst(klient: TestClient, testsett: Testsett):
    par = _par(testsett, "01-okonomi")
    kropp = _kropp(par, _analyse(klient, par), cv="   ")
    _feil(klient.post("/api/forbedre", json=kropp), 400, "TOM_TEKST", "cv")


def test_loggen_har_ingen_cv_tekst(klient: TestClient, testsett: Testsett, caplog, capsys):
    """AD-17: verken CV, annonse eller tekst fra trinn 2 havner i loggen."""
    par = _par(testsett, "01-okonomi")
    kropp = _kropp(par, _analyse(klient, par))
    with caplog.at_level(logging.DEBUG):
        data = klient.post("/api/forbedre", json=kropp).json()
    utskrift = capsys.readouterr()
    logg = "\n".join([r.getMessage() for r in caplog.records] + [utskrift.out, utskrift.err])
    assert "/api/forbedre" in logg
    biter = [linje for linje in par.cv.split("\n") if len(linje) > 20][:5]
    biter += [data["forslag"][0]["rad"][:40]]
    for bit in biter:
        assert bit not in logg
