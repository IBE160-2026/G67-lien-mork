"""Analyseservicen (AD-21, AD-9, AD-20, NFR-11) med spion-port og tellende grenser."""

import base64
import json
import re

import pytest

from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.port import NokkelordSvar
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.services.analyse import MAKS_ANNONSE, AnalyseService
from tests.spion import SpionPort, TellendeGrenser

KLIENT = "127.0.0.1"


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


def _par(testsett: Testsett, testpar_id: str) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == testpar_id)


@pytest.fixture(scope="module")
def okonomi(testsett: Testsett) -> Testpar:
    return _par(testsett, "01-okonomi")


@pytest.fixture(scope="module")
def informatikk(testsett: Testsett) -> Testpar:
    return _par(testsett, "02-informatikk")


def _service(innstillinger: Innstillinger, port, grenser=None) -> AnalyseService:
    return AnalyseService(port, grenser or TellendeGrenser(), innstillinger, PROMPT_VERSJON)


def _fast_port(*nokkelord: str, tittel: str = "T") -> SpionPort:
    return SpionPort(NokkelordSvar(stillingstittel=tittel, nokkelord=list(nokkelord)))


@pytest.fixture
def demo_spion(testsett: Testsett) -> SpionPort:
    return SpionPort(indre=DemoKlient(testsett))


# --- Testpar 01 og rekkefølgen ----------------------------------------------------------


def test_testpar_01_gir_fasiten(demo_innstillinger, demo_spion, okonomi):
    analyse = _service(demo_innstillinger, demo_spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
    )
    assert analyse.score == 58
    assert analyse.sprak == "nb"
    assert len(analyse.nokkelord) == 13
    assert [n.indeks for n in analyse.nokkelord] == list(range(13))
    excel = analyse.nokkelord[0]
    assert (excel.tekst, excel.klassifisering, excel.synonym) == (
        "Microsoft Excel",
        "delvis_treff",
        "Excel",
    )
    assert excel.annonse_sitat is not None
    assert [analyse.nokkelord[i].tekst for i in analyse.gap] == [
        "budsjettering",
        "økonomistyring",
        "fakturering",
        "Power BI",
        "SQL",
    ]
    assert (analyse.fordeling.treff, analyse.fordeling.delvis_treff) == (7, 1)
    assert analyse.fordeling.ikke_funnet == 5
    assert analyse.merknader == []
    assert analyse.nokkelord_gjenbrukt is False
    assert analyse.trinn2_tilgjengelig is False
    assert analyse.endring is None
    assert len(demo_spion.kall) == 1


@pytest.mark.parametrize(
    ("cv", "annonse", "kode", "felt"),
    [
        ("cv", "  \n", Feilkode.TOM_TEKST, "annonse"),
        ("", "", Feilkode.TOM_TEKST, "annonse"),
        (" ", "annonse", Feilkode.TOM_TEKST, "cv"),
        ("", "x" * (MAKS_ANNONSE + 1), Feilkode.TOM_TEKST, "cv"),
        ("Hello", "x" * (MAKS_ANNONSE + 1), Feilkode.ANNONSE_FOR_LANG, "annonse"),
    ],
)
def test_innholdsgrenser_for_sprak_og_port(demo_innstillinger, cv, annonse, kode, felt):
    spion = _fast_port("a")
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, spion).analyser(cv=cv, annonse=annonse, klient_id=KLIENT)
    assert (feil.value.kode, feil.value.felt) == (kode, felt)
    assert spion.kall == []


def test_annonse_pa_maksgrensen_godtas(demo_innstillinger, okonomi):
    annonse = ((okonomi.annonse + "\n") * (MAKS_ANNONSE // len(okonomi.annonse) + 1))[
        :MAKS_ANNONSE
    ]
    analyse = _service(demo_innstillinger, _fast_port("regnskap")).analyser(
        cv=okonomi.cv, annonse=annonse, klient_id=KLIENT
    )
    assert len(analyse.annonse) == MAKS_ANNONSE


def test_ulike_sprak_kaller_ikke_porten(demo_innstillinger, okonomi, informatikk):
    spion = _fast_port("a")
    grenser = TellendeGrenser()
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, spion, grenser).analyser(
            cv=okonomi.cv, annonse=informatikk.annonse, klient_id=KLIENT
        )
    assert feil.value.kode is Feilkode.SPRAK_ULIKT
    assert feil.value.detaljer == {"cv": "nb", "annonse": "en"}
    assert spion.kall == []
    assert grenser.kall == []


def test_annonsens_sprak_sjekkes_for_cv(demo_innstillinger):
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, _fast_port("a")).analyser(
            cv="kort", annonse="Også kort", klient_id=KLIENT
        )
    assert (feil.value.kode, feil.value.felt) == (Feilkode.SPRAK_FOR_KORT, "annonse")


# --- Antall nøkkelord ------------------------------------------------------------------


def test_fa_nokkelord_gir_merknad(demo_innstillinger, okonomi):
    spion = _fast_port("regnskap", "Excel", "SQL", "Power BI", "budsjettering", tittel="Trainee")
    analyse = _service(demo_innstillinger, spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
    )
    assert analyse.merknader == ["FA_NOKKELORD"]
    assert len(analyse.nokkelord) == 5
    assert analyse.stillingstittel == "Trainee"


@pytest.mark.parametrize("nokkelord", [[], ["  ", ""]])
def test_ingen_nokkelord(demo_innstillinger, okonomi, nokkelord):
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, _fast_port(*nokkelord)).analyser(
            cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
        )
    assert feil.value.kode is Feilkode.INGEN_NOKKELORD


def test_nokkelord_uten_ord_fjernes_og_tittel_kanoniseres(demo_innstillinger, okonomi):
    spion = _fast_port("-", "regnskap", " / ", "SQL", "–", tittel="﻿Trainee  \r\n")
    analyse = _service(demo_innstillinger, spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
    )
    assert [n.tekst for n in analyse.nokkelord] == ["regnskap", "SQL"]
    assert analyse.stillingstittel == "Trainee"


@pytest.mark.parametrize("nokkelord", [["-", "/"]])
def test_bare_nokkelord_uten_ord_gir_ingen_nokkelord(demo_innstillinger, okonomi, nokkelord):
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, _fast_port(*nokkelord)).analyser(
            cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
        )
    assert feil.value.kode is Feilkode.INGEN_NOKKELORD


def test_duplikater_fjernes_for_indeksering(demo_innstillinger, okonomi):
    spion = _fast_port("regnskap", "Regnskapet", "SQL", "sql", "Excel")
    analyse = _service(demo_innstillinger, spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
    )
    assert [n.tekst for n in analyse.nokkelord] == ["regnskap", "SQL", "Excel"]
    assert [n.indeks for n in analyse.nokkelord] == [0, 1, 2]


# --- NFR-11 ----------------------------------------------------------------------------


def _setninger(tekst: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?\n]", tekst) if len(s.strip()) >= 20]


@pytest.mark.parametrize("testpar_id", ["01-okonomi", "02-informatikk", "05-laerer"])
def test_porten_far_bare_annonsen(demo_innstillinger, demo_spion, testsett, testpar_id):
    par = _par(testsett, testpar_id)
    _service(demo_innstillinger, demo_spion).analyser(
        cv=par.cv, annonse=par.annonse, klient_id=KLIENT, forrige_cv=par.cv + "\nNy linje."
    )
    assert demo_spion.kall == [((par.annonse,), {})]
    cv_setninger = [s for s in _setninger(par.cv) if s not in par.annonse]
    assert cv_setninger
    for args, kwargs in demo_spion.kall:
        for verdi in (*args, *kwargs.values()):
            assert not any(s in str(verdi) for s in cv_setninger)


# --- Nye forsøk og grenser (AD-10, AD-20) -----------------------------------------------


def test_nytt_forsok_etter_ugyldig_svar(demo_innstillinger, okonomi, testsett):
    spion = SpionPort(indre=DemoKlient(testsett), feil=[AppFeil(Feilkode.UGYLDIG_SVAR)])
    grenser = TellendeGrenser()
    analyse = _service(demo_innstillinger, spion, grenser).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id="10.0.0.7"
    )
    assert analyse.score == 58
    assert len(spion.kall) == 2
    assert grenser.kall == ["10.0.0.7", "10.0.0.7"]


def test_ugyldig_svar_to_ganger_gir_ugyldig_svar(demo_innstillinger, okonomi):
    spion = SpionPort(feil=[AppFeil(Feilkode.UGYLDIG_SVAR)] * 3)
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, spion).analyser(
            cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
        )
    assert feil.value.kode is Feilkode.UGYLDIG_SVAR
    assert len(spion.kall) == 2


def test_tidsavbrudd_proves_ikke_pa_nytt(demo_innstillinger, okonomi):
    spion = SpionPort(feil=[AppFeil(Feilkode.TIDSAVBRUDD)] * 2)
    grenser = TellendeGrenser()
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, spion, grenser).analyser(
            cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
        )
    assert feil.value.kode is Feilkode.TIDSAVBRUDD
    assert len(spion.kall) == 1
    assert len(grenser.kall) == 1


def test_grensefeil_stopper_for_porten(demo_innstillinger, okonomi):
    class FullGrense(TellendeGrenser):
        def reserver_kall(self, klient_id: str) -> None:
            raise AppFeil(Feilkode.GRENSE_TIME)

    spion = _fast_port("a")
    with pytest.raises(AppFeil) as feil:
        _service(demo_innstillinger, spion, FullGrense()).analyser(
            cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
        )
    assert feil.value.kode is Feilkode.GRENSE_TIME
    assert spion.kall == []


# --- Token og gjenbruk (AD-9) ------------------------------------------------------------


def _forste(service: AnalyseService, par: Testpar):
    return service.analyser(cv=par.cv, annonse=par.annonse, klient_id=KLIENT)


def test_gjenbruk_med_gyldig_token(demo_innstillinger, demo_spion, okonomi):
    grenser = TellendeGrenser()
    service = _service(demo_innstillinger, demo_spion, grenser)
    forste = _forste(service, okonomi)
    andre = service.analyser(
        cv=okonomi.cv,
        annonse=okonomi.annonse,
        klient_id=KLIENT,
        nokkelord=[n.tekst for n in forste.nokkelord],
        nokkelord_token=forste.nokkelord_token,
    )
    assert andre.nokkelord_gjenbrukt is True
    assert andre.stillingstittel == forste.stillingstittel
    assert andre.nokkelord_token == forste.nokkelord_token
    assert len(demo_spion.kall) == 1
    assert len(grenser.kall) == 1


def test_tokenformen(demo_innstillinger, demo_spion, okonomi):
    forste = _forste(_service(demo_innstillinger, demo_spion), okonomi)
    hode, signatur = forste.nokkelord_token.split(".")
    data = json.loads(base64.urlsafe_b64decode(hode + "=" * (-len(hode) % 4)))
    assert data == {"stillingstittel": forste.stillingstittel}
    assert re.fullmatch(r"[0-9a-f]{64}", signatur)


def test_endret_liste_gir_nye_nokkelord(demo_innstillinger, demo_spion, okonomi):
    service = _service(demo_innstillinger, demo_spion)
    forste = _forste(service, okonomi)
    liste = [n.tekst for n in forste.nokkelord]
    liste[3] = "kvantefysikk"
    andre = service.analyser(
        cv=okonomi.cv,
        annonse=okonomi.annonse,
        klient_id=KLIENT,
        nokkelord=liste,
        nokkelord_token=forste.nokkelord_token,
    )
    assert andre.nokkelord_gjenbrukt is False
    assert [n.tekst for n in andre.nokkelord] == [n.tekst for n in forste.nokkelord]
    assert len(demo_spion.kall) == 2


def _forfalsket_tittel(token: str) -> str:
    _, signatur = token.split(".")
    hode = base64.urlsafe_b64encode(b'{"stillingstittel":"Sjef"}').rstrip(b"=").decode()
    return f"{hode}.{signatur}"


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode()


@pytest.mark.parametrize(
    "lag_token",
    [
        lambda t: "abc",
        lambda t: "",
        lambda t: "a.b.c",
        lambda t: "!!!.???",
        lambda t: _b64(b"[1,2]") + ".00",
        lambda t: _b64(b'{"stillingstittel":3}') + ".00",
        lambda t: _b64(b"\xff\xfe") + ".00",
        lambda t: t[:-1] + ("0" if t[-1] != "0" else "1"),
        lambda t: t + "æ",
        _forfalsket_tittel,
    ],
)
def test_ugyldig_token_gir_nye_nokkelord_uten_feil(
    demo_innstillinger, demo_spion, okonomi, lag_token
):
    service = _service(demo_innstillinger, demo_spion)
    forste = _forste(service, okonomi)
    andre = service.analyser(
        cv=okonomi.cv,
        annonse=okonomi.annonse,
        klient_id=KLIENT,
        nokkelord=[n.tekst for n in forste.nokkelord],
        nokkelord_token=lag_token(forste.nokkelord_token),
    )
    assert andre.nokkelord_gjenbrukt is False
    assert andre.stillingstittel == forste.stillingstittel
    assert len(demo_spion.kall) == 2


def test_token_gjelder_bare_samme_annonse(demo_innstillinger, okonomi):
    spion = _fast_port("regnskap", "SQL")
    service = _service(demo_innstillinger, spion)
    forste = _forste(service, okonomi)
    andre = service.analyser(
        cv=okonomi.cv,
        annonse=okonomi.annonse + "\nSøknadsfrist snart.",
        klient_id=KLIENT,
        nokkelord=["regnskap", "SQL"],
        nokkelord_token=forste.nokkelord_token,
    )
    assert andre.nokkelord_gjenbrukt is False
    assert len(spion.kall) == 2


def test_token_fra_annen_hemmelighet_er_ugyldig(demo_innstillinger, okonomi, tom_env_fil):
    andre_innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=tom_env_fil)
    assert andre_innstillinger.jwt_secret != demo_innstillinger.jwt_secret
    spion = _fast_port("regnskap", "SQL")
    forste = _forste(_service(demo_innstillinger, spion), okonomi)
    andre = _service(andre_innstillinger, spion).analyser(
        cv=okonomi.cv,
        annonse=okonomi.annonse,
        klient_id=KLIENT,
        nokkelord=["regnskap", "SQL"],
        nokkelord_token=forste.nokkelord_token,
    )
    assert andre.nokkelord_gjenbrukt is False


def test_liste_uten_token_hentes_pa_nytt(demo_innstillinger, demo_spion, okonomi):
    analyse = _service(demo_innstillinger, demo_spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT, nokkelord=["juks"]
    )
    assert analyse.nokkelord_gjenbrukt is False
    assert len(analyse.nokkelord) == 13


# --- Endring (FR-10) -------------------------------------------------------------------


def test_endring_med_forrige_cv(demo_innstillinger, demo_spion, okonomi):
    service = _service(demo_innstillinger, demo_spion)
    forste = _forste(service, okonomi)
    sql = next(n.indeks for n in forste.nokkelord if n.tekst == "SQL")
    andre = service.analyser(
        cv=okonomi.cv + "\nJeg har tatt et kurs i SQL.",
        annonse=okonomi.annonse,
        klient_id=KLIENT,
        nokkelord=[n.tekst for n in forste.nokkelord],
        nokkelord_token=forste.nokkelord_token,
        forrige_cv=okonomi.cv,
    )
    assert andre.nokkelord_gjenbrukt is True
    assert andre.endring is not None
    assert andre.endring.forrige_score == forste.score == 58
    assert andre.endring.ny_score == andre.score > 58
    assert [(e.indeks, e.fra, e.til) for e in andre.endring.endrede] == [
        (sql, "ikke_funnet", "treff")
    ]
    assert sql not in andre.gap


def test_forrige_cv_sprak_sjekkes_ikke(demo_innstillinger, demo_spion, okonomi):
    analyse = _service(demo_innstillinger, demo_spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT, forrige_cv="SQL"
    )
    assert analyse.endring is not None
    assert analyse.endring.forrige_score < analyse.score


def test_uendret_cv_gir_ingen_endrede(demo_innstillinger, demo_spion, okonomi):
    analyse = _service(demo_innstillinger, demo_spion).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT, forrige_cv=okonomi.cv
    )
    assert analyse.endring is not None
    assert analyse.endring.endrede == []
    assert analyse.endring.forrige_score == analyse.endring.ny_score == analyse.score


@pytest.mark.parametrize(
    ("har", "forventet"),
    [
        ({"foresla": True, "skriv_om": True}, True),
        ({"foresla": True, "skriv_om": False}, False),
        ({"foresla": False, "skriv_om": True}, False),
    ],
)
def test_trinn2_tilgjengelig_krever_begge_skrivemodusene(
    demo_innstillinger, okonomi, har, forventet
):
    class Port(SpionPort):
        def har_svar(self, skrivemodus, annonse, cv):
            assert (annonse, cv) == (okonomi.annonse, okonomi.cv)
            return har[skrivemodus]

    port = Port(NokkelordSvar(stillingstittel="T", nokkelord=["regnskap"]))
    analyse = _service(demo_innstillinger, port).analyser(
        cv=okonomi.cv, annonse=okonomi.annonse, klient_id=KLIENT
    )
    assert analyse.trinn2_tilgjengelig is forventet
