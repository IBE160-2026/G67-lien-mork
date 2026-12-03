"""Språkmodellporten (AD-6): tre operasjoner og Pydantic-modellene svarene har.

`hent_nokkelord` får bare stillingsannonsen; CV-en sendes aldri ut i trinn 1 (NFR-11).
Ferdiginnspilte svar lagres i formen til modellene her (`model_dump`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field, StringConstraints

from app.core.klassifisering import Klassifisert

Skrivemodus = Literal["foresla", "skriv_om"]


# Høyst 15 nøkkelord (FR-4). SDK-et legger grensen i skjemaets beskrivelse som et hint til
# modellen og sjekker den selv når svaret tolkes; JSON-formen på svarene er den samme.
MAKS_NOKKELORD = 15


class NokkelordSvar(BaseModel):
    stillingstittel: str
    nokkelord: list[str] = Field(max_length=MAKS_NOKKELORD)


# --- Trinn 2 (AD-11) --------------------------------------------------------------------
# Hvert forbedringsforslag, hver omskrevne tekst, hvert erfaringspunkt og hvert avsnitt har
# minst ett sitat fra CV-en. Språkmodellen lager aldri spørsmål; de lages i `core/sporsmal.py`.

MAKS_FORSLAG = 8

# Tekst fra modellen kan ikke være blank; mellomrom først og sist fjernes.
Tekst = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# Nøkkelordets indeks: et ekte heltall (ikke bool eller streng), aldri negativt.
Indeks = Annotated[int, Field(ge=0, strict=True)]


class Forslag(BaseModel):
    nokkelord_indeks: Indeks
    sitat: str = Field(min_length=1)
    rad: Tekst


class Erfaringspunkt(BaseModel):
    tekst: Tekst
    sitater: list[str] = Field(min_length=1)


class Brevdisposisjon(BaseModel):
    innledning: list[Tekst]
    motivasjon: list[Tekst]
    relevant_erfaring: list[Erfaringspunkt] = Field(min_length=1)
    avslutning: list[Tekst]


class ForeslaSvar(BaseModel):
    """Svaret fra `generer` i skrivemodusen Foreslå."""

    forslag: list[Forslag] = Field(max_length=MAKS_FORSLAG)
    brevdisposisjon: Brevdisposisjon


class Omskriving(BaseModel):
    nokkelord_indeks: Indeks
    sitat: str = Field(min_length=1)
    omskrevet: Tekst


class Avsnitt(BaseModel):
    setninger: list[Tekst] = Field(min_length=1)
    sitater: list[str] = Field(min_length=1)


class Brevutkast(BaseModel):
    avsnitt: list[Avsnitt] = Field(min_length=1)


class SkrivOmSvar(BaseModel):
    """Svaret fra `generer` i skrivemodusen Skriv om."""

    omskrivinger: list[Omskriving] = Field(max_length=MAKS_FORSLAG)
    brevutkast: Brevutkast


Trinn2Svar = ForeslaSvar | SkrivOmSvar

SVARMODELL: dict[Skrivemodus, type[ForeslaSvar] | type[SkrivOmSvar]] = {
    "foresla": ForeslaSvar,
    "skriv_om": SkrivOmSvar,
}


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
