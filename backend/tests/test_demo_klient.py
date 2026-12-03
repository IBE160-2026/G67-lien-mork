"""`DemoKlient` (AD-7): ferdiginnspilte nøkkelord og `BARE_TESTPAR` for ukjente annonser."""

import pytest

from app.adapters.sprakmodell.anthropic_klient import (
    MAKS_ORD_PER_NOKKELORD,
    MAKS_TEGN_PER_NOKKELORD,
)
from app.adapters.sprakmodell.demo_klient import DemoKlient, generer_nokkel, nokkelord_nokkel
from app.adapters.sprakmodell.port import (
    MAKS_NOKKELORD,
    ForeslaSvar,
    NokkelordSvar,
    SkrivOmSvar,
    Sprakmodell,
)
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testsett
from app.core.feilkoder import AppFeil, Feilkode
from app.core.tekst import kanoniser
from app.services.analyse import MIN_NOKKELORD


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def demo(testsett: Testsett) -> DemoKlient:
    return DemoKlient(testsett)


def test_demoklient_oppfyller_porten(demo: DemoKlient):
    assert isinstance(demo, Sprakmodell)


def test_kjent_annonse_gir_innspilt_svar(demo: DemoKlient, testsett: Testsett):
    par = testsett.alle_testpar()[0]
    assert par.id == "01-okonomi"
    svar = demo.hent_nokkelord(par.annonse)
    assert svar.stillingstittel
    assert "Microsoft Excel" in svar.nokkelord


def test_alle_innspilte_svar_har_forventet_form(demo: DemoKlient, testsett: Testsett):
    """De ekte svarene (story 2.2) har formen i FR-4: 10–15 nøkkelord på 1–3 ord."""
    for par in testsett.alle_testpar():
        data = testsett.les_ferdiginnspilt(PROMPT_VERSJON, nokkelord_nokkel(par.annonse))
        svar = NokkelordSvar.model_validate(data)
        assert demo.hent_nokkelord(par.annonse) == svar
        assert svar.stillingstittel.strip(), par.id
        assert MIN_NOKKELORD <= len(svar.nokkelord) <= MAKS_NOKKELORD, par.id
        for nokkelord in svar.nokkelord:
            assert nokkelord == nokkelord.strip() and nokkelord, par.id
            assert 1 <= len(nokkelord.split()) <= MAKS_ORD_PER_NOKKELORD, (par.id, nokkelord)
            assert len(nokkelord) <= MAKS_TEGN_PER_NOKKELORD, (par.id, nokkelord)


def test_innspilt_svar_med_feil_form_gir_ugyldig_svar(testsett: Testsett, tmp_path):
    """Et ødelagt innspilt svar gir `UGYLDIG_SVAR`, ikke en rå pydantic-feil."""
    par = testsett.alle_testpar()[0]
    kopi = Testsett(tmp_path)
    kopi.skriv_ferdiginnspilt(
        PROMPT_VERSJON, nokkelord_nokkel(par.annonse), {"stillingstittel": "T"}
    )
    with pytest.raises(AppFeil) as feil:
        DemoKlient(kopi).hent_nokkelord(par.annonse)
    assert feil.value.kode == Feilkode.UGYLDIG_SVAR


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


def test_ingen_skriv_om_svar_enna(demo: DemoKlient, testsett: Testsett):
    par = testsett.alle_testpar()[0]
    assert demo.har_svar("skriv_om", par.annonse, par.cv) is False
    with pytest.raises(AppFeil) as feil:
        demo.generer("skriv_om", par.cv, par.annonse, [])
    assert feil.value.kode == Feilkode.BARE_TESTPAR


def test_foresla_er_spilt_inn_for_uendret_cv(demo: DemoKlient, testsett: Testsett):
    for par in testsett.alle_testpar():
        assert demo.har_svar("foresla", par.annonse, par.cv) is True
        assert isinstance(demo.generer("foresla", par.cv, par.annonse, []), ForeslaSvar)
        endret = par.cv + "\nNy linje."
        assert demo.har_svar("foresla", par.annonse, endret) is False
        with pytest.raises(AppFeil) as feil:
            demo.generer("foresla", endret, par.annonse, [])
        assert feil.value.kode == Feilkode.BARE_TESTPAR


_FORESLA = {
    "forslag": [{"nokkelord_indeks": 0, "sitat": "Excel", "rad": "Skriv Microsoft Excel."}],
    "brevdisposisjon": {
        "innledning": ["Jeg søker."],
        "motivasjon": [],
        "relevant_erfaring": [{"tekst": "Excel", "sitater": ["Excel"]}],
        "avslutning": [],
    },
}
_SKRIV_OM = {
    "omskrivinger": [{"nokkelord_indeks": 0, "sitat": "Excel", "omskrevet": "Microsoft Excel"}],
    "brevutkast": {"avsnitt": [{"setninger": ["Jeg kan Excel."], "sitater": ["Excel"]}]},
}


@pytest.mark.parametrize(
    ("skrivemodus", "data", "modell"),
    [("foresla", _FORESLA, ForeslaSvar), ("skriv_om", _SKRIV_OM, SkrivOmSvar)],
)
def test_trinn2_svar_tolkes_etter_skrivemodus(tmp_path, skrivemodus, data, modell):
    testsett = Testsett(tmp_path)
    testsett.skriv_ferdiginnspilt("t", generer_nokkel(skrivemodus, "annonse", "cv", "t"), data)
    demo = DemoKlient(testsett, "t")
    svar = demo.generer(skrivemodus, "cv", "annonse", [])
    assert isinstance(svar, modell)
    assert svar.model_dump() == data


def test_trinn2_svar_med_feil_form_gir_ugyldig_svar(tmp_path):
    testsett = Testsett(tmp_path)
    # Et Foreslå-svar lagret under Skriv om har feil form.
    testsett.skriv_ferdiginnspilt("t", generer_nokkel("skriv_om", "annonse", "cv", "t"), _FORESLA)
    with pytest.raises(AppFeil) as feil:
        DemoKlient(testsett, "t").generer("skriv_om", "cv", "annonse", [])
    assert feil.value.kode == Feilkode.UGYLDIG_SVAR


def test_ukjent_skrivemodus_gir_ugyldig_foresporsel(demo: DemoKlient, testsett: Testsett):
    par = testsett.alle_testpar()[0]
    with pytest.raises(AppFeil) as feil:
        demo.generer("tone", par.cv, par.annonse, [])  # type: ignore[arg-type]
    assert feil.value.kode == Feilkode.UGYLDIG_FORESPORSEL
