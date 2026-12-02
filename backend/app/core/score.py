"""Score (FR-6, AD-5): (Treff + 0,5 × Delvis treff) ÷ antall nøkkelord × 100, halvveis rundes opp.

Regnes med heltall, uten flyttall, slik at resultatet er likt på alle maskiner.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import Klassifisering, Klassifisert


@dataclass(frozen=True)
class Fordeling:
    treff: int
    delvis_treff: int
    ikke_funnet: int


@dataclass(frozen=True)
class Score:
    score: int
    fordeling: Fordeling


def _verdi(k: Klassifisert | Klassifisering) -> Klassifisering:
    return k.klassifisering if isinstance(k, Klassifisert) else Klassifisering(k)


def regn_score(klassifiseringer: Sequence[Klassifisert | Klassifisering]) -> Score:
    """Score 0–100 og fordeling. Ingen nøkkelord gir `INGEN_NOKKELORD`."""
    verdier = [_verdi(k) for k in klassifiseringer]
    antall = len(verdier)
    if antall == 0:
        raise AppFeil(Feilkode.INGEN_NOKKELORD)
    treff = verdier.count(Klassifisering.TREFF)
    delvis = verdier.count(Klassifisering.DELVIS_TREFF)
    # (treff + delvis/2) / antall * 100 = 100 * (2*treff + delvis) / (2*antall);
    # å legge til halve nevneren før heltallsdivisjon runder halvveis opp.
    teller = 100 * (2 * treff + delvis)
    nevner = 2 * antall
    score = (2 * teller + nevner) // (2 * nevner)
    return Score(score, Fordeling(treff, delvis, antall - treff - delvis))
