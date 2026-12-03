"""Kanttilfellene i `.docs/testdata/kanttilfeller/` (PRD §7, FR-1, FR-3) gjennom `POST /api/analyse`.

Tekstene leses bare gjennom `adapters/testsett.py`. Normal modus bygges med gyldige
innstillinger, men analysen får en spion-port i stedet for `AnthropicKlient`, så ingen
nettverkskall gjøres; språkkontrollen og innholdsgrensene skal stoppe før porten kalles.
"""

import pytest
from fastapi.testclient import TestClient

from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testsett
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services.analyse import MAKS_ANNONSE, AnalyseService
from app.services.grenser import IngenGrenser
from tests.spion import SpionPort, TellendeGrenser


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture
def normal_innstillinger(gyldig_miljo, tom_env_fil) -> Innstillinger:
    innstillinger = les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil)
    assert innstillinger.demomodus is False
    return innstillinger


@pytest.fixture
def spion() -> SpionPort:
    # Ingen svar og ingen indre port: et kall ville feile, og testene krever null kall.
    return SpionPort()


@pytest.fixture
def grenser() -> TellendeGrenser:
    return TellendeGrenser()


@pytest.fixture
def normal_klient(normal_innstillinger, spion, grenser) -> TestClient:
    app = lag_app(normal_innstillinger)
    app.state.analyse = AnalyseService(spion, grenser, normal_innstillinger, PROMPT_VERSJON)
    return TestClient(app, raise_server_exceptions=False)


def _feil(svar, status: int, kode: str, felt: str | None = None, detaljer=None) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": felt, "detaljer": detaljer}]}


def test_les_kanttilfelle_gir_tekst_uten_markdown(testsett: Testsett):
    annonse = testsett.les_kanttilfelle("ulikt-sprak", "stillingsannonse-engelsk.md")
    assert annonse.startswith("Summer Intern, Software Developer")
    assert "# " not in annonse and "**" not in annonse


@pytest.mark.parametrize(
    ("navn", "fil"),
    [
        ("finnes-ikke", "cv-norsk.md"),
        ("ulikt-sprak", "finnes-ikke.md"),
        ("..", "README.md"),
        ("ulikt-sprak", "../../01-okonomi/cv.md"),
        ("pdf-uten-tekst", "cv-uten-tekst.pdf"),
        ("ulikt-sprak", "forventet.md\n"),
    ],
)
def test_les_kanttilfelle_ugyldig_gir_keyerror(testsett: Testsett, navn: str, fil: str):
    with pytest.raises(KeyError):
        testsett.les_kanttilfelle(navn, fil)


def test_ulikt_sprak(normal_klient, spion, grenser, testsett):
    svar = normal_klient.post(
        "/api/analyse",
        json={
            "cv": testsett.les_kanttilfelle("ulikt-sprak", "cv-norsk.md"),
            "annonse": testsett.les_kanttilfelle("ulikt-sprak", "stillingsannonse-engelsk.md"),
        },
    )
    _feil(svar, 422, "SPRAK_ULIKT", None, {"cv": "nb", "annonse": "en"})
    assert spion.kall == []
    assert grenser.kall == []


def test_tredje_sprak(normal_klient, spion, grenser, testsett):
    svar = normal_klient.post(
        "/api/analyse",
        json={
            "cv": testsett.les_kanttilfelle("tredje-sprak", "cv-norsk.md"),
            "annonse": testsett.les_kanttilfelle("tredje-sprak", "stillingsannonse-tysk.md"),
        },
    )
    _feil(svar, 422, "SPRAK_IKKE_STOTTET", "annonse")
    assert spion.kall == []
    assert grenser.kall == []


def test_tredje_sprak_i_cv_gir_felt_cv(normal_klient, spion, grenser, testsett):
    """Omvendt: tysk tekst i CV-feltet og norsk annonse gir feilen på CV-en."""
    svar = normal_klient.post(
        "/api/analyse",
        json={
            "cv": testsett.les_kanttilfelle("tredje-sprak", "stillingsannonse-tysk.md"),
            "annonse": testsett.les_kanttilfelle("tredje-sprak", "cv-norsk.md"),
        },
    )
    _feil(svar, 422, "SPRAK_IKKE_STOTTET", "cv")
    assert spion.kall == []
    assert grenser.kall == []


def test_kort_tekst(normal_klient, spion, grenser, testsett):
    svar = normal_klient.post(
        "/api/analyse",
        json={
            "cv": testsett.les_kanttilfelle("kort-tekst", "cv-norsk.md"),
            "annonse": testsett.les_kanttilfelle("kort-tekst", "stillingsannonse-kort.md"),
        },
    )
    _feil(svar, 422, "SPRAK_FOR_KORT", "annonse")
    assert spion.kall == []
    assert grenser.kall == []


def test_annonse_for_lang_kommer_fra_tjenesten(
    normal_klient, normal_innstillinger, spion, grenser, testsett
):
    """15 001 tegn gir 400 `ANNONSE_FOR_LANG` fra tjenesten, ikke `UGYLDIG_FORESPORSEL` fra Pydantic."""
    cv = testsett.les_kanttilfelle("ulikt-sprak", "cv-norsk.md")
    annonse = "a" * (MAKS_ANNONSE + 1)
    assert MAKS_ANNONSE == 15_000

    svar = normal_klient.post("/api/analyse", json={"cv": cv, "annonse": annonse})
    _feil(svar, 400, "ANNONSE_FOR_LANG", "annonse")
    assert spion.kall == []
    assert grenser.kall == []

    # Samme feil direkte fra tjenesten, uten API-laget.
    tjeneste = AnalyseService(spion, IngenGrenser(), normal_innstillinger, PROMPT_VERSJON)
    with pytest.raises(AppFeil) as feil:
        tjeneste.analyser(cv=cv, annonse=annonse, klient_id="test")
    assert feil.value.kode == Feilkode.ANNONSE_FOR_LANG
    assert spion.kall == []
    assert grenser.kall == []


def test_akkurat_15000_tegn_er_ikke_for_lang(normal_klient, spion, grenser, testsett):
    """Grensen er «over 15 000»: 15 000 tegn går forbi innholdsgrensen (og stopper på språket)."""
    cv = testsett.les_kanttilfelle("ulikt-sprak", "cv-norsk.md")
    svar = normal_klient.post("/api/analyse", json={"cv": cv, "annonse": "a" * MAKS_ANNONSE})
    # Ett langt «ord»: forbi innholdsgrensen, men under 30 ord, så språkkontrollen stopper.
    _feil(svar, 422, "SPRAK_FOR_KORT", "annonse")
    assert spion.kall == []
    assert grenser.kall == []


@pytest.mark.parametrize(
    ("navn", "cv_fil", "annonse_fil", "kode", "felt"),
    [
        ("ulikt-sprak", "cv-norsk.md", "stillingsannonse-engelsk.md", "SPRAK_ULIKT", None),
        ("tredje-sprak", "cv-norsk.md", "stillingsannonse-tysk.md", "SPRAK_IKKE_STOTTET", "annonse"),
        ("kort-tekst", "cv-norsk.md", "stillingsannonse-kort.md", "SPRAK_FOR_KORT", "annonse"),
    ],
)
def test_kanttilfellene_virker_i_demomodus(
    klient: TestClient, testsett, navn, cv_fil, annonse_fil, kode, felt
):
    """Språkkontrollen gjøres i kode, så kanttilfellene gir samme feil i demomodus uten nøkkel."""
    svar = klient.post(
        "/api/analyse",
        json={
            "cv": testsett.les_kanttilfelle(navn, cv_fil),
            "annonse": testsett.les_kanttilfelle(navn, annonse_fil),
        },
    )
    assert svar.status_code == 422
    [element] = svar.json()["feil"]
    assert (element["kode"], element["felt"]) == (kode, felt)


def test_egen_tekst_i_demomodus_gir_bare_testpar(klient: TestClient, testsett):
    """En norsk tekst som ikke er et testpar (her kanttilfellets CV som annonse) gir `BARE_TESTPAR`."""
    cv = testsett.les_kanttilfelle("ulikt-sprak", "cv-norsk.md")
    annonse = testsett.les_kanttilfelle("tredje-sprak", "cv-norsk.md")
    svar = klient.post("/api/analyse", json={"cv": cv, "annonse": annonse})
    _feil(svar, 422, "BARE_TESTPAR", "annonse")
