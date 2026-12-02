"""Språkkontroll (FR-3, AD-5): avgjøres i kode med `lingua`, aldri med språkmodell.

Bokmål og nynorsk gir `nb`, engelsk gir `en`. Færre enn 30 ord gir `SPRAK_FOR_KORT`;
alt annet eller ukjent språk gir `SPRAK_IKKE_STOTTET`.
"""

import re
from functools import cache
from typing import Literal

from lingua import Language, LanguageDetector, LanguageDetectorBuilder

from app.core.feilkoder import AppFeil, Feilkode

MIN_ORD = 30

_ORD = re.compile(r"\w+")

_STOTTET: dict[Language, Literal["nb", "en"]] = {
    Language.BOKMAL: "nb",
    Language.NYNORSK: "nb",
    Language.ENGLISH: "en",
}


@cache
def hent_detektor() -> LanguageDetector:
    """Én detektor med alle språk, bygd første gang den hentes (`main.py` varmer den)."""
    return LanguageDetectorBuilder.from_all_languages().build()


def varm_opp_detektor() -> None:
    """Bygger detektoren og kjører én deteksjon, slik at `lingua` laster modellene sine
    ved oppstart og ikke ved første forespørsel. Kalles fra `main.py`."""
    hent_detektor().detect_language_of("Dette er en kort tekst. This is a short text.")


def tell_ord(tekst: str) -> int:
    """Antall ord: sammenhengende bokstaver/sifre."""
    return len(_ORD.findall(tekst))


def avgjor_sprak(tekst: str, felt: Literal["cv", "annonse"]) -> Literal["nb", "en"]:
    """Avgjør språket i en kanonisk tekst. `felt` (`cv` eller `annonse`) settes på feilen."""
    if tell_ord(tekst) < MIN_ORD:
        raise AppFeil(Feilkode.SPRAK_FOR_KORT, felt)
    sprak = hent_detektor().detect_language_of(tekst)
    if sprak is None or sprak not in _STOTTET:
        raise AppFeil(Feilkode.SPRAK_IKKE_STOTTET, felt)
    return _STOTTET[sprak]
