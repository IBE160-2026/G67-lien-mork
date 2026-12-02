"""Språkmodellporten (AD-6): tre operasjoner og Pydantic-modellene svarene har.

`hent_nokkelord` får bare stillingsannonsen; CV-en sendes aldri ut i trinn 1 (NFR-11).
Ferdiginnspilte svar lagres i formen til modellene her (`model_dump`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel

from app.core.klassifisering import Klassifisert

Skrivemodus = Literal["foresla", "skriv_om"]


class NokkelordSvar(BaseModel):
    stillingstittel: str
    nokkelord: list[str]


class Trinn2Svar(BaseModel):
    """Plassholder for svaret fra `generer`. Fylles ut i Epic 3 (AD-11, AD-20)."""


@runtime_checkable
class Sprakmodell(Protocol):
    def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
        """Nøkkelordene og stillingstittelen fra den kanoniske stillingsannonsen."""
        ...

    def generer(
        self,
        skrivemodus: Skrivemodus,
        cv: str,
        annonse: str,
        klassifiserte_nokkelord: Sequence[Klassifisert],
    ) -> Trinn2Svar:
        """Alt for skrivemodusen i ett kall."""
        ...

    def har_svar(self, skrivemodus: Skrivemodus, annonse: str, cv: str) -> bool:
        """Om `generer` kan svare for disse tekstene."""
        ...
