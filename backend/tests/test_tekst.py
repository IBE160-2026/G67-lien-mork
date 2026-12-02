"""Kanonisk tekst (AD-18)."""

import unicodedata

import pytest

from app.core.tekst import kanoniser


def test_crlf_bom_og_mellomrom_pa_slutten():
    assert kanoniser("\ufeffA  \r\nB\t\r\n\r\n") == "A\nB"


def test_nfd_blir_nfc():
    nfd = unicodedata.normalize("NFD", "pårørende")
    assert nfd != "pårørende"
    resultat = kanoniser(nfd)
    assert resultat == "pårørende"
    assert unicodedata.is_normalized("NFC", resultat)


def test_nulltegn_og_enslig_cr():
    assert kanoniser("a\x00b\rc") == "ab\nc"


def test_tomme_linjer_forst_og_sist():
    assert kanoniser("\n\n  \nA\n \n") == "A"


def test_tomme_linjer_inni_beholdes():
    assert kanoniser("A\n\n\nB") == "A\n\n\nB"


@pytest.mark.parametrize(
    "tekst",
    [
        "",
        "\ufeffA  \r\nB\t\r\n\r\n",
        unicodedata.normalize("NFD", "pårørende"),
        "a\x00b\rc",
        "\n\n  \nA\n \n",
        "e\x00\u0301 \r\n\r\n x\ufeff\u0301\r",
        "  innrykk beholdes\n\tog her",
    ],
)
def test_idempotent(tekst: str):
    assert kanoniser(kanoniser(tekst)) == kanoniser(tekst)
