"""Grenser mot misbruk (AD-10, NFR-12): `MinneGrenser` alene og gjennom `POST /api/analyse`."""

import threading

import pytest
from fastapi.testclient import TestClient

from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services.analyse import AnalyseService
from app.services.grenser import IngenGrenser, MinneGrenser
from tests.spion import SpionPort


class FalskKlokke:
    def __init__(self, start: float = 1000.0) -> None:
        self.na = start

    def __call__(self) -> float:
        return self.na


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def okonomi(testsett: Testsett) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == "01-okonomi")


@pytest.fixture
def normal_innstillinger(gyldig_miljo, tom_env_fil) -> Innstillinger:
    return les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil)


def _kode(feil: pytest.ExceptionInfo[AppFeil]) -> Feilkode:
    return feil.value.kode


# --- MinneGrenser -------------------------------------------------------------------------


def test_tjue_kall_og_sa_grense_time():
    grenser = MinneGrenser(klokke=FalskKlokke())
    for _ in range(20):
        grenser.reserver_kall("10.0.0.1")
    with pytest.raises(AppFeil) as feil:
        grenser.reserver_kall("10.0.0.1")
    assert _kode(feil) is Feilkode.GRENSE_TIME
    assert feil.value.kode.status == 429


def test_grensen_gjelder_per_klient():
    grenser = MinneGrenser(klokke=FalskKlokke())
    for _ in range(20):
        grenser.reserver_kall("10.0.0.1")
    grenser.reserver_kall("10.0.0.2")


def test_avvist_kall_teller_ikke():
    klokke = FalskKlokke()
    grenser = MinneGrenser(klokke=klokke)
    for _ in range(20):
        grenser.reserver_kall("k")
    for _ in range(5):
        with pytest.raises(AppFeil):
            grenser.reserver_kall("k")
    klokke.na += 3601
    for _ in range(20):
        grenser.reserver_kall("k")


def test_glidende_vindu():
    klokke = FalskKlokke()
    grenser = MinneGrenser(klokke=klokke)
    for _ in range(10):
        grenser.reserver_kall("k")
    klokke.na += 1800
    for _ in range(10):
        grenser.reserver_kall("k")
    with pytest.raises(AppFeil):
        grenser.reserver_kall("k")
    # De ti første er nå eldre enn 60 minutter; de ti siste er fortsatt i vinduet.
    klokke.na += 1801
    for _ in range(10):
        grenser.reserver_kall("k")
    with pytest.raises(AppFeil):
        grenser.reserver_kall("k")


def test_tre_genereringer_per_fingeravtrykk():
    grenser = MinneGrenser(klokke=FalskKlokke())
    for _ in range(3):
        grenser.reserver_generering("abc")
    with pytest.raises(AppFeil) as feil:
        grenser.reserver_generering("abc")
    assert _kode(feil) is Feilkode.GRENSE_TRINN2
    grenser.reserver_generering("def")


def test_samtidige_kall_gir_noyaktig_tjue():
    grenser = MinneGrenser()
    start = threading.Barrier(50, timeout=5)
    resultater: list[bool] = []
    unntak: list[BaseException] = []
    las = threading.Lock()

    def kall() -> None:
        try:
            start.wait()
            try:
                grenser.reserver_kall("10.0.0.1")
                ok = True
            except AppFeil as feil:
                if feil.kode is not Feilkode.GRENSE_TIME:
                    raise
                ok = False
            with las:
                resultater.append(ok)
        except BaseException as feil:  # noqa: BLE001 - samles og sjekkes i hovedtråden
            with las:
                unntak.append(feil)

    traader = [threading.Thread(target=kall) for _ in range(50)]
    for t in traader:
        t.start()
    for t in traader:
        t.join(timeout=10)
    assert not any(t.is_alive() for t in traader)
    assert unntak == []
    assert len(resultater) == 50
    assert resultater.count(True) == 20


def test_klienter_utenfor_vinduet_fjernes():
    klokke = FalskKlokke()
    grenser = MinneGrenser(klokke=klokke)
    grenser.reserver_kall("10.0.0.1")
    klokke.na += 3601
    grenser.reserver_kall("10.0.0.2")
    assert list(grenser._kall) == ["10.0.0.2"]


@pytest.mark.parametrize(
    "argumenter",
    [{"maks_kall": 0}, {"maks_genereringer": 0}, {"vindu_sekunder": 0}, {"vindu_sekunder": -1}],
)
def test_ugyldige_argumenter(argumenter):
    with pytest.raises(ValueError):
        MinneGrenser(**argumenter)


def test_tellerne_lagrer_ikke_tekst():
    grenser = MinneGrenser(klokke=FalskKlokke())
    grenser.reserver_kall("10.0.0.1")
    grenser.reserver_generering("f" * 64)
    lagret = {
        k: {n: list(t) for n, t in v.items()} for k, v in vars(grenser).items() if isinstance(v, dict)
    }
    assert lagret == {"_kall": {"10.0.0.1": [1000.0]}, "_genereringer": {"f" * 64: [1000.0]}}


# --- Valg av grenser i oppsettet (AD-7) ---------------------------------------------------


def test_normal_modus_velger_minnegrenser(normal_innstillinger):
    app = lag_app(normal_innstillinger)
    assert isinstance(app.state.grenser, MinneGrenser)
    assert app.state.analyse._grenser is app.state.grenser


def test_demomodus_velger_ingen_grenser(demo_innstillinger):
    app = lag_app(demo_innstillinger)
    assert isinstance(app.state.grenser, IngenGrenser)


# --- Gjennom analysen ---------------------------------------------------------------------


def test_nytt_forsok_bruker_to_av_tjue(demo_innstillinger, okonomi, testsett):
    grenser = MinneGrenser(klokke=FalskKlokke())
    spion = SpionPort(indre=DemoKlient(testsett), feil=[AppFeil(Feilkode.UGYLDIG_SVAR)])
    service = AnalyseService(spion, grenser, demo_innstillinger, PROMPT_VERSJON)
    service.analyser(cv=okonomi.cv, annonse=okonomi.annonse, klient_id="k")
    assert len(spion.kall) == 2
    for _ in range(18):
        service.analyser(cv=okonomi.cv, annonse=okonomi.annonse, klient_id="k")
    with pytest.raises(AppFeil) as feil:
        service.analyser(cv=okonomi.cv, annonse=okonomi.annonse, klient_id="k")
    assert _kode(feil) is Feilkode.GRENSE_TIME
    assert len(spion.kall) == 20


def _normal_klient(
    innstillinger: Innstillinger, testsett: Testsett
) -> tuple[TestClient, SpionPort, FalskKlokke]:
    """Appen i normal modus med en spion-port og en falsk klokke i `MinneGrenser`."""
    app = lag_app(innstillinger)
    assert isinstance(app.state.grenser, MinneGrenser)
    klokke = FalskKlokke()
    spion = SpionPort(indre=DemoKlient(testsett))
    app.state.grenser = MinneGrenser(klokke=klokke)
    app.state.analyse = AnalyseService(spion, app.state.grenser, innstillinger, PROMPT_VERSJON)
    return TestClient(app, raise_server_exceptions=False), spion, klokke


def test_nfr12_det_21_kallet_avvises(normal_innstillinger, testsett, okonomi):
    k, spion, klokke = _normal_klient(normal_innstillinger, testsett)
    kropp = {"cv": okonomi.cv, "annonse": okonomi.annonse}
    for _ in range(20):
        assert k.post("/api/analyse", json=kropp).status_code == 200

    svar = k.post("/api/analyse", json=kropp)
    assert svar.status_code == 429
    assert svar.json() == {"feil": [{"kode": "GRENSE_TIME", "felt": None, "detaljer": None}]}
    assert len(spion.kall) == 20

    klokke.na += 3601
    assert k.post("/api/analyse", json=kropp).status_code == 200
    assert len(spion.kall) == 21


def test_videresendingshoder_leses_ikke(normal_innstillinger, testsett, okonomi):
    k, spion, _ = _normal_klient(normal_innstillinger, testsett)
    kropp = {"cv": okonomi.cv, "annonse": okonomi.annonse}
    for _ in range(20):
        assert k.post("/api/analyse", json=kropp).status_code == 200
    for hoder in ({"X-Forwarded-For": "1.2.3.4"}, {"Forwarded": "for=1.2.3.4"}):
        svar = k.post("/api/analyse", json=kropp, headers=hoder)
        assert svar.status_code == 429
    assert len(spion.kall) == 20
    assert list(k.app.state.grenser._kall) == ["testclient"]  # type: ignore[attr-defined]


def test_demomodus_har_ingen_grense(demo_innstillinger, okonomi):
    k = TestClient(lag_app(demo_innstillinger), raise_server_exceptions=False)
    kropp = {"cv": okonomi.cv, "annonse": okonomi.annonse}
    for _ in range(21):
        assert k.post("/api/analyse", json=kropp).status_code == 200
