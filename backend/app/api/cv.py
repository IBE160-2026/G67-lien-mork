"""`POST /api/cv/pdf` (AD-22): eneste sted en PDF tas imot.

Ruten gir opplastingsstrømmen til `services/pdf.py`, som leser den i biter, avviser filer
over 5 MB og ber PDF-adapteren lese ut teksten. Filnavnet og innholdet logges aldri.

Filen skal aldri skrives til disk. Starlette legger opplastinger over 1 MB i en midlertidig
fil, så forespørselskroppen begrenses her til 5 MB pluss plass til multipart-rammen, og
grensen for når Starlette går over til disk heves til den samme størrelsen. Da blir
opplastingen alltid liggende i minnet. Kropper over grensen avvises med `PDF_UGYLDIG` uten
at resten leses.
"""

import re
from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.routing import APIRoute
from starlette.formparsers import MultiPartParser
from starlette.types import Message

from app.api.avhengigheter import hent_pdf_service
from app.api.skjema import CvSvar, FeilSvar
from app.core.feilkoder import AppFeil, Feilkode
from app.services.pdf import MAKS_PDF, PdfService

# Plass til multipart-grenser og delhoder rundt selve filen.
MAKS_KROPP = MAKS_PDF + 64 * 1024

# Bare ASCII-sifre (`str.isdigit` godtar også f.eks. «²» og andre skrifters sifre).
_LENGDE = re.compile(r"[0-9]+")

# Opplastinger opp til `MAKS_KROPP` blir liggende i minnet (standard er 1 MB).
MultiPartParser.spool_max_size = max(MultiPartParser.spool_max_size, MAKS_KROPP)


class _ForStorKropp(HTTPException):
    """Signal fra den tellende `receive` ut av FastAPIs kroppslesing (som slipper `HTTPException` gjennom)."""

    def __init__(self) -> None:
        super().__init__(status_code=413)


def _pdf_ugyldig() -> AppFeil:
    return AppFeil(Feilkode.PDF_UGYLDIG, felt="pdf")


class _BegrensetKropp(APIRoute):
    """Avviser kropper over `MAKS_KROPP`: på `Content-Length` før lesing, ellers mens den leses."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def med_grense(request: Request) -> Response:
            lengde = request.headers.get("content-length")
            if lengde is not None and (not _LENGDE.fullmatch(lengde) or int(lengde) > MAKS_KROPP):
                raise _pdf_ugyldig()

            lest = 0
            motta = request.receive

            async def tellende_receive() -> Message:
                nonlocal lest
                melding = await motta()
                if melding["type"] == "http.request":
                    lest += len(melding.get("body", b""))
                    if lest > MAKS_KROPP:
                        raise _ForStorKropp()
                return melding

            try:
                return await handler(Request(request.scope, tellende_receive))
            except _ForStorKropp:
                raise _pdf_ugyldig() from None

        return med_grense


router = APIRouter(prefix="/api", route_class=_BegrensetKropp)

_FEIL: dict[int | str, dict[str, Any]] = {status: {"model": FeilSvar} for status in (400, 422, 500)}


@router.post("/cv/pdf", response_model=CvSvar, responses=_FEIL)
def last_opp_pdf(
    fil: Annotated[UploadFile, File()],
    service: Annotated[PdfService, Depends(hent_pdf_service)],
) -> CvSvar:
    # Synkron rute: utlesingen er CPU-arbeid og kjøres i trådpoolen. Bare strømmen gis
    # videre; filnavnet brukes aldri.
    return CvSvar(cv=service.les_cv(fil.file))
