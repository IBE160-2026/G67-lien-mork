"""Sitatkontrollen i kjernen (AD-11): ordrette sitater og nøkkelord som er Ikke funnet."""

import pytest

from app.adapters.testsett import Testsett
from app.core.klassifisering import Del, uthev
from app.core.sitatkontroll import (
    dele_setninger,
    nevnte_ikke_funnet,
    normaliser_mellomrom,
    sitat_i_cv,
)


@pytest.fixture(scope="module")
def cv() -> str:
    return Testsett().alle_testpar()[0].cv


def test_normaliser_mellomrom():
    assert normaliser_mellomrom("  a\n\tb   c \r\n") == "a b c"
    assert normaliser_mellomrom(" \n ") == ""


def test_ordrett_sitat_bestar(cv: str):
    assert sitat_i_cv("Daglig kundeservice og oppfølging av reklamasjoner", cv)


def test_sitat_med_andre_linjeskift_og_mellomrom_bestar(cv: str):
    assert sitat_i_cv("Daglig  kundeservice og\noppfølging   av reklamasjoner", cv)


def test_linjeskift_inne_i_en_setning_i_cv_en_bestar():
    cv = "Profil\n\nJeg har jobbet med kundeservice\nog reklamasjoner i tre år."
    assert sitat_i_cv("kundeservice og reklamasjoner", cv)


@pytest.mark.parametrize(
    "sitat",
    [
        "Kassaoppgjør og varemottak - God teamfølelse",  # over to listepunkter
        "Kassaoppgjør og varemottak -",  # inn i neste listepunkt
        "Coop Extra Fana, 2022–2025 - Daglig kundeservice",
        "reklamasjoner Kassaoppgjør",
    ],
)
def test_sitat_over_flere_listepunkter_feiler(cv: str, sitat: str):
    assert not sitat_i_cv(sitat, cv)


def test_sitat_over_blank_linje_feiler():
    cv = "Jeg har jobbet med kundeservice.\n\nJeg har god teamfølelse."
    assert sitat_i_cv("Jeg har jobbet med kundeservice.", cv)
    assert not sitat_i_cv("kundeservice. Jeg har god", cv)


@pytest.mark.parametrize(
    "sitat", ["xcel", "e", "Daglig kundeserv", "aglig kundeservice", "-", "."]
)
def test_ordbiter_og_sitat_uten_ord_feiler(cv: str, sitat: str):
    assert not sitat_i_cv(sitat, cv)


def test_hele_ord_bestar(cv: str):
    assert sitat_i_cv("Excel", cv)
    assert sitat_i_cv("Excel (formler, pivottabeller, diagrammer)", cv)


def test_endret_ord_feiler(cv: str):
    assert not sitat_i_cv("Daglig kundeservice og oppfølging av klager", cv)


def test_oppdiktet_sitat_feiler(cv: str):
    assert not sitat_i_cv("Fem års erfaring med SQL og Power BI", cv)


@pytest.mark.parametrize("sitat", ["", "   ", "\n"])
def test_tomt_sitat_feiler(cv: str, sitat: str):
    assert not sitat_i_cv(sitat, cv)


def test_store_og_sma_bokstaver_teller(cv: str):
    assert not sitat_i_cv("daglig kundeservice og oppfølging av reklamasjoner", cv)


def test_nevnte_ikke_funnet_folger_treff_regelen_og_rekkefolgen():
    ikke_funnet = ["budsjettering", "Power BI", "SQL"]
    tekst = "Jeg har brukt SQL og Power-BI i flere prosjekter."
    assert nevnte_ikke_funnet(tekst, ikke_funnet, "nb") == ["Power BI", "SQL"]
    # Bøyning teller, et ord med «sql» inni gjør det ikke.
    assert nevnte_ikke_funnet("God på budsjetteringen.", ikke_funnet, "nb") == ["budsjettering"]
    assert nevnte_ikke_funnet("Kjenner MySQL godt.", ikke_funnet, "nb") == []


def test_nevnte_ikke_funnet_via_synonym_gir_nokkelordet():
    assert nevnte_ikke_funnet("I write JS every day.", ["Docker", "JavaScript"], "en") == [
        "JavaScript"
    ]
    assert nevnte_ikke_funnet("Ran an FEA study.", ["finite element analysis"], "en") == [
        "finite element analysis"
    ]


def test_dele_setninger():
    tekst = "Jeg søker stillingen. Har du spørsmål?\nTa kontakt!  Hilsen Ingrid"
    assert dele_setninger(tekst) == [
        "Jeg søker stillingen.",
        "Har du spørsmål?",
        "Ta kontakt!",
        "Hilsen Ingrid",
    ]
    assert dele_setninger("  \n ") == []


def test_uthev_nokkelord_i_sitat():
    sitat = uthev("Holdt presentasjoner for studenter", ["presentasjon"], "nb")
    assert sitat.deler == [
        Del("Holdt ", False),
        Del("presentasjoner", True),
        Del(" for studenter", False),
    ]
    uten = uthev("Kassaoppgjør og varemottak", ["SQL"], "nb")
    assert uten.deler == [Del("Kassaoppgjør og varemottak", False)]


def test_uthev_to_uttrykk_i_samme_tekst():
    tekst = "Used Git and pull requests in a team of five"
    sitat = uthev(tekst, ["pull requests", "Git"], "en")
    assert sitat.deler == [
        Del("Used ", False),
        Del("Git", True),
        Del(" and ", False),
        Del("pull requests", True),
        Del(" in a team of five", False),
    ]
    assert sitat.tekst == tekst


def test_uthev_overlappende_flerordsuttrykk_beholder_forste_og_lengste():
    tekst = "Ran finite element analysis to compare three designs"
    uttrykk = ["element analysis", "finite element", "finite element analysis"]
    sitat = uthev(tekst, uttrykk, "en")
    assert sitat.deler == [
        Del("Ran ", False),
        Del("finite element analysis", True),
        Del(" to compare three designs", False),
    ]
    assert sitat.tekst == tekst
