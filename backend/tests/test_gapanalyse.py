"""Gapanalysen (FR-8): Ikke funnet i nøkkelordlistens rekkefølge."""

from app.core.gapanalyse import gap_indekser
from app.core.klassifisering import Klassifisering, klassifiser_alle

T, D, I = Klassifisering.TREFF, Klassifisering.DELVIS_TREFF, Klassifisering.IKKE_FUNNET


def test_gap_rekkefolge():
    assert gap_indekser([I, T, I]) == [0, 2]


def test_ingen_gap():
    assert gap_indekser([T, D]) == []


def test_gap_fra_klassifisering():
    klassifisert = klassifiser_alle(["Python", "Excel", "Java"], "Jeg kan Excel.", "nb")
    assert gap_indekser(klassifisert) == [0, 2]
