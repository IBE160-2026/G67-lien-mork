"""PDF-utlesing (AD-22): ett brukstilfelle, `les_cv`, for `POST /api/cv/pdf`.

Filen leses i biter inn i minnet og avvises så snart den er over 5 MB; den skrives
aldri til disk og logges aldri. Den må starte med `%PDF-`. Selve utlesingen gjøres av
PDF-adapteren (pypdf), som `main.py` bygger og gir hit. Teksten kanoniseres, og færre
enn 20 ikke-blanke tegn betyr at PDF-en ikke har et tekstlag (f.eks. et skannet bilde).
"""

from __future__ import annotations

from typing import Protocol

from app.core.feilkoder import AppFeil, Feilkode
from app.core.tekst import kanoniser

MAKS_PDF = 5 * 1024 * 1024
BIT = 64 * 1024
PDF_START = b"%PDF-"
MIN_TEGN = 20
ERSTATNING = "�"


class PdfLeser(Protocol):
    """Porten for PDF-utlesing. Gir `AppFeil(PDF_UGYLDIG)` når filen ikke kan leses."""

    def les_tekst(self, data: bytes) -> str: ...


class Lesbar(Protocol):
    """Strømmen med filen; `read(n)` gir høyst `n` byte, og `b""` ved slutten."""

    def read(self, n: int = -1, /) -> bytes: ...


def _ugyldig() -> AppFeil:
    return AppFeil(Feilkode.PDF_UGYLDIG, felt="pdf")


def les_inn(fil: Lesbar, maks: int = MAKS_PDF, bit: int = BIT) -> bytes:
    """Leser strømmen i biter og avbryter med `PDF_UGYLDIG` så snart den er over `maks`."""
    deler: list[bytes] = []
    totalt = 0
    while True:
        del_ = fil.read(bit)
        if not del_:
            break
        totalt += len(del_)
        if totalt > maks:
            raise _ugyldig()
        deler.append(del_)
    return b"".join(deler)


def ikke_blanke_tegn(tekst: str) -> int:
    """Synlige tegn: skrivbare, ikke mellomrom og ikke erstatningstegnet U+FFFD."""
    return sum(
        1 for tegn in tekst if tegn.isprintable() and not tegn.isspace() and tegn != ERSTATNING
    )


class PdfService:
    def __init__(self, leser: PdfLeser) -> None:
        self._leser = leser

    def les_cv(self, fil: Lesbar) -> str:
        """Den kanoniske teksten i PDF-en, eller `PDF_UGYLDIG` / `PDF_UTEN_TEKST`."""
        data = les_inn(fil)
        if not data.startswith(PDF_START):
            raise _ugyldig()
        # Ensomme surrogater fra utlesingen kan ikke kodes som UTF-8; de blir «?».
        rå = self._leser.les_tekst(data).encode("utf-8", "replace").decode("utf-8")
        tekst = kanoniser(rå)
        if ikke_blanke_tegn(tekst) < MIN_TEGN:
            raise AppFeil(Feilkode.PDF_UTEN_TEKST, felt="pdf")
        return tekst
