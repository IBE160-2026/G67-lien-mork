"""Feilkontrakten (AD-15): alle feilkoder og HTTP-statusen deres står bare her.

Backend sender aldri meldingstekst; frontend slår opp norsk tekst på koden i
`frontend/lib/meldinger.ts`. Nye koder legges inn her og i `meldinger.ts` i samme commit.
"""

from enum import StrEnum
from typing import Any


class Feilkode(StrEnum):
    TOM_TEKST = "TOM_TEKST"
    ANNONSE_FOR_LANG = "ANNONSE_FOR_LANG"
    PDF_UGYLDIG = "PDF_UGYLDIG"
    PDF_UTEN_TEKST = "PDF_UTEN_TEKST"
    SPRAK_ULIKT = "SPRAK_ULIKT"
    SPRAK_IKKE_STOTTET = "SPRAK_IKKE_STOTTET"
    SPRAK_FOR_KORT = "SPRAK_FOR_KORT"
    INGEN_NOKKELORD = "INGEN_NOKKELORD"
    BARE_TESTPAR = "BARE_TESTPAR"
    NOKKELORD_UGYLDIG = "NOKKELORD_UGYLDIG"
    GRENSE_TIME = "GRENSE_TIME"
    GRENSE_TRINN2 = "GRENSE_TRINN2"
    TIDSAVBRUDD = "TIDSAVBRUDD"
    UGYLDIG_SVAR = "UGYLDIG_SVAR"
    SITATKONTROLL_FEILET = "SITATKONTROLL_FEILET"
    IKKE_INNLOGGET = "IKKE_INNLOGGET"
    FEIL_INNLOGGING = "FEIL_INNLOGGING"
    EPOST_I_BRUK = "EPOST_I_BRUK"
    SAMTYKKE_MANGLER = "SAMTYKKE_MANGLER"
    IKKE_FUNNET = "IKKE_FUNNET"
    UGYLDIG_FORESPORSEL = "UGYLDIG_FORESPORSEL"
    INTERN_FEIL = "INTERN_FEIL"

    @property
    def status(self) -> int:
        """HTTP-statusen for koden."""
        return STATUS[self]


STATUS: dict[Feilkode, int] = {
    Feilkode.TOM_TEKST: 400,
    Feilkode.ANNONSE_FOR_LANG: 400,
    Feilkode.PDF_UGYLDIG: 400,
    Feilkode.PDF_UTEN_TEKST: 422,
    Feilkode.SPRAK_ULIKT: 422,
    Feilkode.SPRAK_IKKE_STOTTET: 422,
    Feilkode.SPRAK_FOR_KORT: 422,
    Feilkode.INGEN_NOKKELORD: 422,
    Feilkode.BARE_TESTPAR: 422,
    Feilkode.NOKKELORD_UGYLDIG: 400,
    Feilkode.GRENSE_TIME: 429,
    Feilkode.GRENSE_TRINN2: 429,
    Feilkode.TIDSAVBRUDD: 504,
    Feilkode.UGYLDIG_SVAR: 502,
    Feilkode.SITATKONTROLL_FEILET: 502,
    Feilkode.IKKE_INNLOGGET: 401,
    Feilkode.FEIL_INNLOGGING: 401,
    Feilkode.EPOST_I_BRUK: 409,
    Feilkode.SAMTYKKE_MANGLER: 400,
    Feilkode.IKKE_FUNNET: 404,
    Feilkode.UGYLDIG_FORESPORSEL: 400,
    Feilkode.INTERN_FEIL: 500,
}

# Gyldige verdier for `felt` i feilkontrakten (None betyr `null`).
FELT: frozenset[str] = frozenset({"annonse", "cv", "pdf", "epost", "passord", "navn"})


class AppFeil(Exception):
    """Feil fra services og kjerne. Oversettes til feilkontrakten i `main.py`.

    `str(feil)` gir bare koden, aldri innhold, slik at den trygt kan havne i en logg.
    """

    def __init__(
        self,
        kode: Feilkode,
        felt: str | None = None,
        detaljer: dict[str, Any] | None = None,
    ) -> None:
        if felt is not None and felt not in FELT:
            raise ValueError(f"Ukjent felt i feilkontrakten: {felt!r}")
        super().__init__(str(kode))
        self.kode = kode
        self.felt = felt
        self.detaljer = detaljer

    @property
    def status(self) -> int:
        return self.kode.status


def feilsvar(
    kode: Feilkode,
    felt: str | None = None,
    detaljer: dict[str, Any] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Bygger svarkroppen `{"feil": [{"kode", "felt", "detaljer"}]}`."""
    return {"feil": [{"kode": str(kode), "felt": felt, "detaljer": detaljer}]}
