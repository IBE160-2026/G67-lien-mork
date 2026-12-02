"""Gapanalyse (FR-8): nøkkelordene som er Ikke funnet, i nøkkelordlistens rekkefølge."""

from collections.abc import Sequence

from app.core.klassifisering import Klassifisering, Klassifisert


def gap_indekser(klassifiseringer: Sequence[Klassifisert | Klassifisering]) -> list[int]:
    """Indeksene til nøkkelordene som er Ikke funnet, i stigende rekkefølge."""
    return [
        i
        for i, k in enumerate(klassifiseringer)
        if (k.klassifisering if isinstance(k, Klassifisert) else Klassifisering(k))
        == Klassifisering.IKKE_FUNNET
    ]
