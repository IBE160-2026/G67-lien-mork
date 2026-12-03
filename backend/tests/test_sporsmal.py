"""Spørsmål for nøkkelord som er Ikke funnet (FR-12, FR-13, AD-11)."""

from app.adapters.testsett import Testsett
from app.core.klassifisering import Klassifisering, Klassifisert, klassifiser_alle
from app.core.sporsmal import Sporsmal, lag_sporsmal


def test_ett_sporsmal_per_ikke_funnet_i_rekkefolge():
    par = Testsett().alle_testpar()[0]
    fasit = Testsett().les_fasit(par.id)
    klassifiserte = klassifiser_alle([n for n, _ in fasit.forventet], par.cv, par.sprak)

    sporsmal = lag_sporsmal(klassifiserte)

    forventet = [
        i for i, k in enumerate(klassifiserte) if k.klassifisering == Klassifisering.IKKE_FUNNET
    ]
    assert len(sporsmal) == 5
    assert [s.nokkelord_indeks for s in sporsmal] == forventet
    assert all(s.type == "sporsmal" for s in sporsmal)
    assert [klassifiserte[s.nokkelord_indeks].tekst.casefold() for s in sporsmal] == [
        "budsjettering",
        "økonomistyring",
        "fakturering",
        "power bi",
        "sql",
    ]


def test_ingen_sporsmal_uten_ikke_funnet():
    assert lag_sporsmal([Klassifisert("Excel", Klassifisering.TREFF, None, None)]) == []
    assert lag_sporsmal([]) == []


def test_sporsmal_har_bare_type_og_indeks():
    assert vars(Sporsmal(3)) == {"nokkelord_indeks": 3, "type": "sporsmal"}
