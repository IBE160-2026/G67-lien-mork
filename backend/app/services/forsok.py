"""Budsjett for nye forsøk mot språkmodellen (AD-20, NFR-2, NFR-3).

Både analyse og forbedre bruker `kall_med_budsjett`. Svar uten forventet form
(`UGYLDIG_SVAR`) og feilet sitatkontroll (`SITATKONTROLL_FEILET`) deler budsjettet;
`TIDSAVBRUDD` og alle andre feil prøves aldri på nytt. Funksjonen som gis inn,
reserverer selv et kall hos `Grenser` før hvert forsøk (AD-10).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from app.core.feilkoder import AppFeil, Feilkode

T = TypeVar("T")

BUDSJETT = 2

PROVES_PA_NYTT: frozenset[Feilkode] = frozenset(
    {Feilkode.UGYLDIG_SVAR, Feilkode.SITATKONTROLL_FEILET}
)


def kall_med_budsjett(fn: Callable[[], T], budsjett: int = BUDSJETT) -> T:
    """Kaller `fn` høyst `budsjett` ganger. Er budsjettet brukt opp, kastes siste feil."""
    if budsjett < 1:
        raise ValueError("Budsjettet må være minst 1")
    siste: AppFeil | None = None
    for _ in range(budsjett):
        try:
            return fn()
        except AppFeil as feil:
            if feil.kode not in PROVES_PA_NYTT:
                raise
            siste = feil
    assert siste is not None
    raise siste
