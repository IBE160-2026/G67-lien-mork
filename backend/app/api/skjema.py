"""Pydantic-modellene for API-et. Fasit for de genererte TypeScript-typene (AD-16)."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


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


Sprak = Literal["nb", "en"]
KlassifiseringVerdi = Literal["treff", "delvis_treff", "ikke_funnet"]
Merknad = Literal["FA_NOKKELORD"]


class CvSvar(BaseModel):
    """`POST /api/cv/pdf` (AD-22): den kanoniske teksten som ble lest ut av PDF-en."""

    cv: str


class AnalyseForesporsel(BaseModel):
    """`POST /api/analyse` (AD-21). Innholdsgrenser sjekkes i services, ikke her (AD-15).

    Ukjente felter (f.eks. `testpar_id`) avvises med `UGYLDIG_FORESPORSEL`."""

    model_config = ConfigDict(extra="forbid")

    cv: str
    annonse: str
    nokkelord: list[str] | None = None
    nokkelord_token: str | None = None
    forrige_cv: str | None = None


class SitatDel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tekst: str
    uthevet: bool


class Sitat(BaseModel):
    """Segmenter av sitatet, aldri tegnposisjoner (AD-21)."""

    model_config = ConfigDict(from_attributes=True)

    deler: list[SitatDel]


class NokkelordResultat(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    indeks: int
    tekst: str
    klassifisering: KlassifiseringVerdi
    sitat: Sitat | None
    synonym: str | None
    annonse_sitat: Sitat | None


class Fordeling(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    treff: int
    delvis_treff: int
    ikke_funnet: int


class EndretNokkelord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    indeks: int
    fra: KlassifiseringVerdi
    til: KlassifiseringVerdi


class Endring(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    forrige_score: int
    ny_score: int
    endrede: list[EndretNokkelord]


class AnalyseResultat(BaseModel):
    """Analysekontrakten (AD-21). Samme form i Resultat, Forbedre, lagring og historikk."""

    model_config = ConfigDict(from_attributes=True)

    cv: str
    annonse: str
    sprak: Sprak
    stillingstittel: str
    nokkelord: list[NokkelordResultat]
    score: int
    fordeling: Fordeling
    gap: list[int]
    merknader: list[Merknad]
    nokkelord_token: str
    nokkelord_gjenbrukt: bool
    trinn2_tilgjengelig: bool
    endring: Endring | None
