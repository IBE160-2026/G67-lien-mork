"""`POST /api/konto` (FR-17, AD-13): registrering med samtykke.

Ruten kanoniserer e-posten og gir den videre med passordet og samtykket til
kontoservicen. Passordet kanoniseres aldri: det brukes nøyaktig slik det ble skrevet.
Svaret har bare kontoens id og e-post; innlogging er et eget kall (story 4.2).
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.api.avhengigheter import hent_konto_service
from app.api.skjema import FeilSvar, KontoForesporsel, KontoSvar, KontoUt
from app.core.tekst import kanoniser
from app.services.konto import KontoService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (400, 409, 500)}


@router.post(
    "/konto",
    status_code=status.HTTP_201_CREATED,
    response_model=KontoSvar,
    responses=_FEIL,
)
def registrer(
    foresporsel: KontoForesporsel,
    service: Annotated[KontoService, Depends(hent_konto_service)],
) -> KontoSvar:
    konto = service.registrer(
        epost=kanoniser(foresporsel.epost),
        passord=foresporsel.passord,
        samtykke=foresporsel.samtykke,
    )
    return KontoSvar(konto=KontoUt.model_validate(konto))
