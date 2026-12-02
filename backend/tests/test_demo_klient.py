"""`DemoKlient` (AD-7): ferdiginnspilte nøkkelord og `BARE_TESTPAR` for ukjente annonser."""

import pytest

from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.port import NokkelordSvar, Sprakmodell
from app.adapters.testsett import Testsett
from app.core.feilkoder import AppFeil, Feilkode
from app.core.tekst import kanoniser


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def demo(testsett: Testsett) -> DemoKlient:
    return DemoKlient(testsett)


def test_demoklient_oppfyller_porten(demo: DemoKlient):
    assert isinstance(demo, Sprakmodell)


def test_kjent_annonse_gir_fasitens_nokkelord(demo: DemoKlient, testsett: Testsett):
    par = testsett.alle_testpar()[0]
    assert par.id == "01-okonomi"
    svar = demo.hent_nokkelord(par.annonse)
    assert len(svar.nokkelord) == 13
    assert svar.nokkelord[:2] == ["Microsoft Excel", "regnskap"]


def test_alle_testpar_gir_nokkelord_i_tabellrekkefolge(demo: DemoKlient, testsett: Testsett):
    for par in testsett.alle_testpar():
        fasit = testsett.les_fasit(par.id)
        assert demo.hent_nokkelord(par.annonse) == NokkelordSvar(
            stillingstittel=par.stillingstittel,
            nokkelord=[nokkelord for nokkelord, _ in fasit.forventet],
        )


def test_crlf_annonse_finner_samme_svar(demo: DemoKlient, testsett: Testsett):
    annonse = testsett.alle_testpar()[0].annonse
    crlf = annonse.replace("\n", "\r\n") + "\r\n"
    assert demo.hent_nokkelord(kanoniser(crlf)) == demo.hent_nokkelord(annonse)
    # Klienten kanoniserer selv også, så rå CRLF-tekst gir samme svar.
    assert demo.hent_nokkelord(crlf) == demo.hent_nokkelord(annonse)


@pytest.mark.parametrize("annonse", ["En helt annen annonse", ""])
def test_ukjent_annonse_gir_bare_testpar(demo: DemoKlient, annonse: str):
    with pytest.raises(AppFeil) as feil:
        demo.hent_nokkelord(annonse)
    assert feil.value.kode == Feilkode.BARE_TESTPAR
    assert feil.value.felt == "annonse"


def test_endret_annonse_gir_bare_testpar(demo: DemoKlient, testsett: Testsett):
    annonse = testsett.alle_testpar()[0].annonse + "\nEkstra linje."
    with pytest.raises(AppFeil) as feil:
        demo.hent_nokkelord(annonse)
    assert feil.value.kode == Feilkode.BARE_TESTPAR


@pytest.mark.parametrize("skrivemodus", ["foresla", "skriv_om"])
def test_ingen_trinn2_svar_enna(demo: DemoKlient, testsett: Testsett, skrivemodus):
    par = testsett.alle_testpar()[0]
    assert demo.har_svar(skrivemodus, par.annonse, par.cv) is False
    with pytest.raises(AppFeil) as feil:
        demo.generer(skrivemodus, par.cv, par.annonse, [])
    assert feil.value.kode == Feilkode.BARE_TESTPAR
