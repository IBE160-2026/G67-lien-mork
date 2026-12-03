"""Grenser mot misbruk (AD-10, NFR-12): `MinneGrenser` alene, i analysen og i trinn 2."""

import threading

import pytest
from fastapi.testclient import TestClient

from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.core.fingeravtrykk import fingeravtrykk
from app.main import lag_app
from app.services.analyse import AnalyseService
from app.services.forbedre import ForbedreService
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


# --- Gjennom trinn 2 (story 3.4) ----------------------------------------------------------


class GenererSpion:
    """Spion-port for trinn 2: teller kall til `hent_nokkelord` og `generer`.

    `generer` kaster først feilene i `feil` (én per kall), deretter svarer den indre porten.
    Med `fast_cv` svarer den med det innspilte svaret for den CV-en uansett hvilken CV som
    sendes (for en endret CV der sitatene fortsatt står ordrett)."""

    def __init__(
        self, indre: DemoKlient, feil: list[AppFeil] | None = None, fast_cv: str | None = None
    ) -> None:
        self.indre = indre
        self.feil = list(feil or [])
        self.fast_cv = fast_cv
        self.nokkelord_kall = 0
        self.generer_kall = 0

    def hent_nokkelord(self, annonse: str):
        self.nokkelord_kall += 1
        return self.indre.hent_nokkelord(annonse)

    def generer(self, skrivemodus, cv, annonse, klassifiserte):
        self.generer_kall += 1
        if self.feil:
            raise self.feil.pop(0)
        return self.indre.generer(skrivemodus, self.fast_cv or cv, annonse, klassifiserte)

    def har_svar(self, skrivemodus, annonse: str, cv: str) -> bool:
        return self.indre.har_svar(skrivemodus, annonse, cv)

    @property
    def alle_kall(self) -> int:
        return self.nokkelord_kall + self.generer_kall


def _forbedre_service(
    innstillinger: Innstillinger, port: GenererSpion, grenser: MinneGrenser
) -> tuple[AnalyseService, ForbedreService]:
    analyse = AnalyseService(port, grenser, innstillinger, PROMPT_VERSJON)
    return analyse, ForbedreService(analyse, port, grenser)


def _forbedre_kropp(analyse: AnalyseService, par: Testpar) -> dict:
    resultat = analyse.analyser(cv=par.cv, annonse=par.annonse, klient_id="k")
    return {
        "cv": par.cv,
        "annonse": par.annonse,
        "nokkelord": [n.tekst for n in resultat.nokkelord],
        "nokkelord_token": resultat.nokkelord_token,
    }


def test_generering_reserveres_for_forste_kall(demo_innstillinger, okonomi, testsett):
    """Reservasjonen skjer før porten kalles: en full grense gir null kall."""
    grenser = MinneGrenser(klokke=FalskKlokke())
    port = GenererSpion(DemoKlient(testsett))
    analyse, service = _forbedre_service(demo_innstillinger, port, grenser)
    kropp = _forbedre_kropp(analyse, okonomi)
    for _ in range(3):
        grenser.reserver_generering(fingeravtrykk("grense", okonomi.annonse, okonomi.cv))
    with pytest.raises(AppFeil) as feil:
        service.forbedre(**kropp, skrivemodus="foresla", klient_id="k")
    assert _kode(feil) is Feilkode.GRENSE_TRINN2
    assert port.generer_kall == 0


def test_feilet_generering_teller_og_gis_ikke_tilbake(demo_innstillinger, okonomi, testsett):
    grenser = MinneGrenser(klokke=FalskKlokke())
    port = GenererSpion(DemoKlient(testsett), feil=[AppFeil(Feilkode.TIDSAVBRUDD)])
    analyse, service = _forbedre_service(demo_innstillinger, port, grenser)
    kropp = _forbedre_kropp(analyse, okonomi)

    with pytest.raises(AppFeil) as feil:
        service.forbedre(**kropp, skrivemodus="foresla", klient_id="k")
    assert _kode(feil) is Feilkode.TIDSAVBRUDD
    for modus in ("skriv_om", "foresla"):
        service.forbedre(**kropp, skrivemodus=modus, klient_id="k")
    kall_for = port.generer_kall
    with pytest.raises(AppFeil) as feil:
        service.forbedre(**kropp, skrivemodus="foresla", klient_id="k")
    assert _kode(feil) is Feilkode.GRENSE_TRINN2
    assert port.generer_kall == kall_for == 3


def _normal_klient_trinn2(
    innstillinger: Innstillinger, port: GenererSpion
) -> tuple[TestClient, MinneGrenser]:
    """Appen i normal modus med spion-porten bak både analysen og forbedre."""
    app = lag_app(innstillinger)
    assert isinstance(app.state.grenser, MinneGrenser)
    grenser = MinneGrenser(klokke=FalskKlokke())
    app.state.grenser = grenser
    app.state.analyse, app.state.forbedre = _forbedre_service(innstillinger, port, grenser)
    return TestClient(app, raise_server_exceptions=False), grenser


def test_fjerde_generering_gir_grense_trinn2(normal_innstillinger, testsett, okonomi):
    port = GenererSpion(DemoKlient(testsett))
    k, _ = _normal_klient_trinn2(normal_innstillinger, port)
    analyse = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse}).json()
    kropp = {
        "cv": okonomi.cv,
        "annonse": okonomi.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
    }
    for modus in ("foresla", "skriv_om", "foresla"):
        assert k.post("/api/forbedre", json={**kropp, "skrivemodus": modus}).status_code == 200
    kall_for = port.alle_kall

    svar = k.post("/api/forbedre", json={**kropp, "skrivemodus": "skriv_om"})
    assert svar.status_code == 429
    assert svar.json() == {"feil": [{"kode": "GRENSE_TRINN2", "felt": None, "detaljer": None}]}
    assert port.alle_kall == kall_for  # null kall til porten


def test_feilet_generering_teller_gjennom_ruten(normal_innstillinger, testsett, okonomi):
    port = GenererSpion(DemoKlient(testsett), feil=[AppFeil(Feilkode.TIDSAVBRUDD)])
    k, _ = _normal_klient_trinn2(normal_innstillinger, port)
    analyse = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse}).json()
    kropp = {
        "cv": okonomi.cv,
        "annonse": okonomi.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
        "skrivemodus": "foresla",
    }
    assert k.post("/api/forbedre", json=kropp).status_code == 504
    assert k.post("/api/forbedre", json=kropp).status_code == 200
    assert k.post("/api/forbedre", json=kropp).status_code == 200
    kall_for = port.alle_kall
    svar = k.post("/api/forbedre", json=kropp)
    assert svar.status_code == 429
    assert svar.json()["feil"][0]["kode"] == "GRENSE_TRINN2"
    assert port.alle_kall == kall_for


def test_endret_cv_far_nye_tre_genereringer(demo_innstillinger, okonomi, testsett):
    """Grensen gjelder annonse + CV: en endret CV har sitt eget budsjett på 3."""
    grenser = MinneGrenser(klokke=FalskKlokke())
    port = GenererSpion(DemoKlient(testsett), fast_cv=okonomi.cv)
    analyse, service = _forbedre_service(demo_innstillinger, port, grenser)

    original = _forbedre_kropp(analyse, okonomi)
    for _ in range(3):
        service.forbedre(**original, skrivemodus="foresla", klient_id="k")
    with pytest.raises(AppFeil) as feil:
        service.forbedre(**original, skrivemodus="foresla", klient_id="k")
    assert _kode(feil) is Feilkode.GRENSE_TRINN2

    endret_cv = okonomi.cv + "\n\nErfaring med kasse og kundeservice."
    resultat = analyse.analyser(cv=endret_cv, annonse=okonomi.annonse, klient_id="k")
    endret = {
        **original,
        "cv": endret_cv,
        "nokkelord": [n.tekst for n in resultat.nokkelord],
        "nokkelord_token": resultat.nokkelord_token,
    }
    for _ in range(3):
        service.forbedre(**endret, skrivemodus="foresla", klient_id="k")
    kall_for = port.generer_kall
    with pytest.raises(AppFeil) as feil:
        service.forbedre(**endret, skrivemodus="foresla", klient_id="k")
    assert _kode(feil) is Feilkode.GRENSE_TRINN2
    assert port.generer_kall == kall_for == 6


def test_demomodus_har_ingen_grense_i_trinn2(demo_innstillinger, okonomi):
    k = TestClient(lag_app(demo_innstillinger), raise_server_exceptions=False)
    assert isinstance(k.app.state.grenser, IngenGrenser)  # type: ignore[attr-defined]
    analyse = k.post("/api/analyse", json={"cv": okonomi.cv, "annonse": okonomi.annonse}).json()
    kropp = {
        "cv": okonomi.cv,
        "annonse": okonomi.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
    }
    for modus in ("foresla", "skriv_om", "foresla", "skriv_om"):
        assert k.post("/api/forbedre", json={**kropp, "skrivemodus": modus}).status_code == 200
