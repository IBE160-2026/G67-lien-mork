"""Testsettet (AD-8, AD-18): testparene, fasitene og de ferdiginnspilte svarene."""

import json
import shutil
from pathlib import Path

import pytest

from app.adapters.sprakmodell.demo_klient import generer_nokkel, nokkelord_nokkel
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import FERDIGINNSPILT, TESTDATA, Testsett, fjern_markdown
from app.core.fingeravtrykk import fingeravtrykk
from app.core.klassifisering import Klassifisering
from app.core.tekst import kanoniser

# Skrivemodusene som er spilt inn for alle testparene (Skriv om kommer i story 3.3).
INNSPILTE_SKRIVEMODUSER = ("foresla",)

IDER = ["01-okonomi", "02-informatikk", "03-sykepleie", "04-ingenior", "05-laerer"]
FAGFELT = {
    "01-okonomi": ("Økonomi", "nb"),
    "02-informatikk": ("Informatikk", "en"),
    "03-sykepleie": ("Sykepleie", "nb"),
    "04-ingenior": ("Ingeniørfag", "en"),
    "05-laerer": ("Lærerutdanning", "nb"),
}


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


def test_fem_testpar_sortert_pa_id(testsett: Testsett):
    par = testsett.alle_testpar()
    assert [p.id for p in par] == IDER
    for p in par:
        assert (p.fagfelt, p.sprak) == FAGFELT[p.id]
        assert p.stillingstittel
        # Stillingstittelen er annonsens første overskrift.
        assert p.annonse.split("\n", 1)[0] == p.stillingstittel


def test_tekstene_er_kanoniske_og_uten_markdown_merker(testsett: Testsett):
    for p in testsett.alle_testpar():
        for tekst in (p.cv, p.annonse):
            assert tekst == kanoniser(tekst)
            assert "**" not in tekst
            assert not any(linje.lstrip().startswith("#") for linje in tekst.split("\n"))
        # Listestreker beholdes.
        assert "\n- " in p.annonse


def test_fjern_markdown():
    tekst = "# Tittel\r\n\r\n## Del\r\n\r\n**Fet** tekst\r\n- punkt\r\n"
    assert fjern_markdown(tekst) == "Tittel\n\nDel\n\nFet tekst\n- punkt"


def test_crlf_gir_samme_tekst(testsett: Testsett, tmp_path: Path):
    """Testdata sjekket ut med CRLF (core.autocrlf) gir samme tekst og fingeravtrykk."""
    kopi = tmp_path / "crlf"
    shutil.copytree(TESTDATA / IDER[0], kopi / IDER[0])
    for fil in (kopi / IDER[0]).glob("*.md"):
        innhold = fil.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        fil.write_bytes(innhold)
    original = testsett.alle_testpar()[0]
    crlf = Testsett(kopi).alle_testpar()[0]
    assert crlf == original
    assert Testsett(kopi).les_fasit(IDER[0]) == testsett.les_fasit(IDER[0])


def test_fasit_for_okonomi(testsett: Testsett):
    fasit = testsett.les_fasit("01-okonomi")
    assert len(fasit.forventet) == 13
    assert fasit.forventet[0] == ("Microsoft Excel", Klassifisering.DELVIS_TREFF)
    assert fasit.forventet[1] == ("regnskap", Klassifisering.TREFF)
    assert fasit.forventet[-1] == ("SQL", Klassifisering.IKKE_FUNNET)
    assert fasit.gap == ["budsjettering", "økonomistyring", "fakturering", "Power BI", "SQL"]


@pytest.mark.parametrize("testpar_id", IDER)
def test_fasitens_gap_stemmer_med_tabellen(testsett: Testsett, testpar_id: str):
    fasit = testsett.les_fasit(testpar_id)
    assert 10 <= len(fasit.forventet) <= 15
    assert fasit.gap == [n for n, k in fasit.forventet if k == Klassifisering.IKKE_FUNNET]


def test_ukjent_testpar_gir_keyerror(testsett: Testsett):
    with pytest.raises(KeyError):
        testsett.les_fasit("finnes-ikke")


@pytest.mark.parametrize("testpar_id", ["..", "../01-okonomi", "01-okonomi/..", "01-OKONOMI", ""])
def test_ugyldig_testpar_id_gir_keyerror(testsett: Testsett, testpar_id: str):
    with pytest.raises(KeyError):
        testsett.les_fasit(testpar_id)


@pytest.mark.parametrize("testpar_id", IDER)
def test_ferdiginnspilt_nokkelordsvar_finnes(testsett: Testsett, testpar_id: str):
    """AD-18: fingeravtrykket av annonsen lest fra disk peker på en svarfil."""
    par = next(p for p in testsett.alle_testpar() if p.id == testpar_id)
    assert testsett.les_ferdiginnspilt(PROMPT_VERSJON, nokkelord_nokkel(par.annonse)) is not None


def test_ingen_foreldrelose_svarfiler(testsett: Testsett):
    """Svarmappa har nøyaktig ett nøkkelordsvar og ett Foreslå-svar per testpar, `KONTROLL.md`
    og ingen andre filer (Skriv om spilles inn i story 3.3).

    Bare den gjeldende promptversjonen har svar; eldre mapper slettes ved ny innspilling."""
    rot = TESTDATA / FERDIGINNSPILT
    assert [m.name for m in rot.iterdir()] == [PROMPT_VERSJON]
    mappe = rot / PROMPT_VERSJON
    filer = {fil.name for fil in mappe.iterdir()}
    forventet = {f"{nokkelord_nokkel(p.annonse)}.json" for p in testsett.alle_testpar()} | {
        f"{generer_nokkel(modus, p.annonse, p.cv)}.json"
        for p in testsett.alle_testpar()
        for modus in INNSPILTE_SKRIVEMODUSER
    }
    assert filer == forventet | {"KONTROLL.md"}


def test_skriv_og_les_ferdiginnspilt(tmp_path: Path):
    testsett = Testsett(tmp_path)
    nokkel = fingeravtrykk("nokkelord", "9", "annonse")
    assert testsett.les_ferdiginnspilt("9", nokkel) is None
    data = {"stillingstittel": "Lærer", "nokkelord": ["økonomistyring"]}
    sti = testsett.skriv_ferdiginnspilt("9", nokkel, data)
    assert sti == tmp_path / "ferdiginnspilt" / "9" / f"{nokkel}.json"
    raw = sti.read_bytes()
    assert "økonomistyring".encode() in raw  # ensure_ascii=False
    assert b"\r\n" not in raw
    assert json.loads(raw.decode("utf-8")) == data
    assert testsett.les_ferdiginnspilt("9", nokkel) == data


@pytest.mark.parametrize(
    ("versjon", "nokkel"),
    [("1", "../hemmelig"), ("1", "ABC"), ("../1", "a" * 64), ("..", "a" * 64), (".", "a" * 64)],
)
def test_ugyldig_sti_avvises(tmp_path: Path, versjon: str, nokkel: str):
    with pytest.raises(ValueError):
        Testsett(tmp_path).les_ferdiginnspilt(versjon, nokkel)
