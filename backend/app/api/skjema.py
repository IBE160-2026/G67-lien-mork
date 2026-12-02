"""Pydantic-modellene for API-et. Fasit for de genererte TypeScript-typene (AD-16)."""

from typing import Any, Literal

from pydantic import BaseModel


class StatusSvar(BaseModel):
    demomodus: bool
    prompt_versjon: str
    modell: str


class FeilElement(BaseModel):
    kode: str
    felt: str | None = None
    detaljer: dict[str, Any] | None = None


class FeilSvar(BaseModel):
    feil: list[FeilElement]


class TestparSvar(BaseModel):
    """Et testpar for demoskjermen. Fasiten er aldri med (AD-8)."""

    id: str
    fagfelt: str
    stillingstittel: str
    sprak: Literal["nb", "en"]
    cv: str
    annonse: str
