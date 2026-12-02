"""Budsjettet for nye forsøk (AD-20) og grenseporten (AD-10)."""

import pytest

from app.core.feilkoder import AppFeil, Feilkode
from app.services.forsok import kall_med_budsjett
from app.services.grenser import Grenser, IngenGrenser


class Teller:
    def __init__(self, *utfall):
        self.utfall = list(utfall)
        self.antall = 0

    def __call__(self):
        self.antall += 1
        verdi = self.utfall.pop(0)
        if isinstance(verdi, Exception):
            raise verdi
        return verdi


def test_lykkes_forste_gang():
    fn = Teller("ok")
    assert kall_med_budsjett(fn) == "ok"
    assert fn.antall == 1


@pytest.mark.parametrize("kode", [Feilkode.UGYLDIG_SVAR, Feilkode.SITATKONTROLL_FEILET])
def test_prover_pa_nytt_en_gang(kode):
    fn = Teller(AppFeil(kode), "ok")
    assert kall_med_budsjett(fn) == "ok"
    assert fn.antall == 2


def test_brukt_opp_budsjett_gir_siste_feil():
    fn = Teller(AppFeil(Feilkode.SITATKONTROLL_FEILET), AppFeil(Feilkode.UGYLDIG_SVAR), "ok")
    with pytest.raises(AppFeil) as feil:
        kall_med_budsjett(fn)
    assert feil.value.kode is Feilkode.UGYLDIG_SVAR
    assert fn.antall == 2


@pytest.mark.parametrize(
    "unntak", [AppFeil(Feilkode.TIDSAVBRUDD), AppFeil(Feilkode.BARE_TESTPAR), RuntimeError("x")]
)
def test_andre_feil_proves_ikke_pa_nytt(unntak):
    fn = Teller(unntak, "ok")
    with pytest.raises(type(unntak)):
        kall_med_budsjett(fn)
    assert fn.antall == 1


def test_budsjett_under_en_avvises():
    with pytest.raises(ValueError):
        kall_med_budsjett(lambda: None, budsjett=0)


def test_ingen_grenser_slar_aldri_inn():
    grenser = IngenGrenser()
    assert isinstance(grenser, Grenser)
    for _ in range(100):
        grenser.reserver_kall("127.0.0.1")
        grenser.reserver_generering("a" * 64)
