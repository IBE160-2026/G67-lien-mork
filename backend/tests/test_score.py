"""Scoreregelen (FR-6): heltall, halvveis rundes opp."""

import pytest

from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import Klassifisering, klassifiser_alle
from app.core.score import Fordeling, regn_score

T, D, I = Klassifisering.TREFF, Klassifisering.DELVIS_TREFF, Klassifisering.IKKE_FUNNET


def _liste(antall: int, treff: int, delvis: int) -> list[Klassifisering]:
    return [T] * treff + [D] * delvis + [I] * (antall - treff - delvis)


@pytest.mark.parametrize(
    ("antall", "treff", "delvis", "forventet"),
    [
        (12, 7, 1, 63),
        (13, 7, 1, 58),
        (3, 0, 1, 17),
        (4, 0, 1, 13),
        (10, 7, 0, 70),
        (8, 0, 0, 0),
        (5, 5, 0, 100),
        (5, 0, 5, 50),
    ],
)
def test_score(antall, treff, delvis, forventet):
    resultat = regn_score(_liste(antall, treff, delvis))
    assert resultat.score == forventet
    assert resultat.fordeling == Fordeling(treff, delvis, antall - treff - delvis)


def test_ingen_nokkelord():
    with pytest.raises(AppFeil) as feil:
        regn_score([])
    assert feil.value.kode == Feilkode.INGEN_NOKKELORD


def test_score_tar_klassifiserte_nokkelord():
    assert regn_score(klassifiser_alle(["Excel", "R"], "Excel", "nb")).score == 50
