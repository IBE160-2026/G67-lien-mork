"""Språkmodellporten (AD-6): tre operasjoner og Pydantic-modellene svarene har.

`hent_nokkelord` får bare stillingsannonsen; CV-en sendes aldri ut i trinn 1 (NFR-11).
Ferdiginnspilte svar lagres i formen til modellene her (`model_dump`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field

from app.core.klassifisering import Klassifisert

Skrivemodus = Literal["foresla", "skriv_om"]


# Høyst 15 nøkkelord (FR-4). SDK-et legger grensen i skjemaets beskrivelse som et hint til
# modellen og sjekker den selv når svaret tolkes; JSON-formen på svarene er den samme.
MAKS_NOKKELORD = 15


class NokkelordSvar(BaseModel):
    stillingstittel: str
    nokkelord: list[str] = Field(max_length=MAKS_NOKKELORD)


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
