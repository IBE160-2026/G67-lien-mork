"""Spørsmål for nøkkelord som er Ikke funnet (FR-12, FR-13, AD-11).

Lages deterministisk, ett per nøkkelord som er Ikke funnet, i nøkkelordenes rekkefølge.
Ingen sitat og ingen tekst fra språkmodellen; frontend viser spørsmålsteksten fra
`meldinger.ts` på CV-ens språk.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.core.klassifisering import Klassifisering, Klassifisert


@dataclass(frozen=True)
class Sporsmal:
    nokkelord_indeks: int
    type: Literal["sporsmal"] = "sporsmal"


def lag_sporsmal(klassifiserte: Sequence[Klassifisert]) -> list[Sporsmal]:
    """Ett spørsmål per nøkkelord som er Ikke funnet; indeksen er nøkkelordets identitet."""
    return [
        Sporsmal(nokkelord_indeks=i)
        for i, k in enumerate(klassifiserte)
        if k.klassifisering == Klassifisering.IKKE_FUNNET
    ]
