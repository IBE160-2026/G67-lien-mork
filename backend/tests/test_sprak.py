"""Språkkontroll (FR-3, AD-5). Innebygde tekster; testsettet leses ikke her."""

import pytest
from fastapi.testclient import TestClient

from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.core.sprak import MIN_ORD, avgjor_sprak, hent_detektor, tell_ord
from app.main import lag_app

BOKMAL_MED_ENGELSKE_TERMER = (
    "Jeg er en erfaren økonom med åtte års erfaring fra rapportering og analyse i "
    "offentlig sektor. Jeg jobber daglig med Excel, Power BI og SQL, og har god "
    "erfaring med stakeholder management på tvers av avdelinger. Jeg trives med å "
    "bygge gode dashbord og forklare tall for ledelsen."
)

NYNORSK = (
    "Eg er ein erfaren sjukepleiar som har arbeidd ved sjukehuset i fleire år. Eg "
    "likar å hjelpe pasientane og pårørande, og eg har god kunnskap om medisinar og "
    "stell. No ønskjer eg nye utfordringar i ei stilling der eg kan bruke kompetansen "
    "min og lære meir saman med andre."
)

ENGELSK = (
    "I am an experienced accountant with eight years of experience in reporting and "
    "analysis in the public sector. I work daily with Excel, Power BI and SQL, and I "
    "enjoy building dashboards and explaining numbers to management teams across the "
    "organisation in a clear way."
)

TYSK = (
    "Wir suchen eine erfahrene Buchhalterin oder einen erfahrenen Buchhalter mit "
    "mehreren Jahren Berufserfahrung im Rechnungswesen. Sie arbeiten täglich mit Excel "
    "und SQL und erstellen Berichte für die Geschäftsleitung. Wir bieten ein angenehmes "
    "Arbeitsumfeld und flexible Arbeitszeiten in einem modernen Büro."
)


@pytest.mark.parametrize(
    ("tekst", "forventet"),
    [(BOKMAL_MED_ENGELSKE_TERMER, "nb"), (NYNORSK, "nb"), (ENGELSK, "en")],
)
def test_stottede_sprak(tekst: str, forventet: str):
    assert tell_ord(tekst) >= MIN_ORD
    assert avgjor_sprak(tekst, "cv") == forventet


def test_tysk_er_ikke_stottet():
    assert tell_ord(TYSK) >= MIN_ORD
    with pytest.raises(AppFeil) as feil:
        avgjor_sprak(TYSK, "annonse")
    assert feil.value.kode is Feilkode.SPRAK_IKKE_STOTTET
    assert feil.value.felt == "annonse"


@pytest.mark.parametrize("felt", ["cv", "annonse"])
def test_29_ord_er_for_kort(felt: str):
    tekst = " ".join(ENGELSK.split()[:29])
    assert tell_ord(tekst) == 29
    with pytest.raises(AppFeil) as feil:
        avgjor_sprak(tekst, felt)
    assert feil.value.kode is Feilkode.SPRAK_FOR_KORT
    assert feil.value.felt == felt


def test_30_ord_er_nok():
    tekst = " ".join(ENGELSK.split()[:30])
    assert tell_ord(tekst) == 30
    assert avgjor_sprak(tekst, "cv") == "en"


def test_tom_tekst_er_for_kort():
    with pytest.raises(AppFeil) as feil:
        avgjor_sprak("", "cv")
    assert feil.value.kode is Feilkode.SPRAK_FOR_KORT


def test_lengde_sjekkes_for_deteksjon():
    with pytest.raises(AppFeil) as feil:
        avgjor_sprak("Guten Tag, wie geht es Ihnen?", "annonse")
    assert feil.value.kode is Feilkode.SPRAK_FOR_KORT


def test_tell_ord_teller_bokstaver_og_sifre():
    assert tell_ord("Power BI, SQL-2019 og æøå!  --  ") == 6
    assert tell_ord("  \n ... ") == 0


def test_detektoren_er_bygd_en_gang_for_forste_foresporsel(demo_innstillinger: Innstillinger):
    hent_detektor.cache_clear()
    app = lag_app(demo_innstillinger)
    assert hent_detektor.cache_info().misses == 1
    TestClient(app).get("/api/status")
    avgjor_sprak(ENGELSK, "cv")
    assert hent_detektor.cache_info().misses == 1
    assert hent_detektor() is hent_detektor()
