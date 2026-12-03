"""`POST /api/forbedre` (AD-20): kanoniserer tekstene og kaller forbedreservicen."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_forbedre_service, hent_klient_id
from app.api.skjema import FeilSvar, ForbedreForesporsel, ForbedreSvar
from app.core.tekst import kanoniser
from app.services.forbedre import ForbedreService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {
    status: {"model": FeilSvar} for status in (400, 422, 429, 500, 502, 504)
}


@router.post("/forbedre", response_model=ForbedreSvar, responses=_FEIL)
def forbedre(
    foresporsel: ForbedreForesporsel,
    service: Annotated[ForbedreService, Depends(hent_forbedre_service)],
    klient_id: Annotated[str, Depends(hent_klient_id)],
) -> ForbedreSvar:
    resultat = service.forbedre(
        cv=kanoniser(foresporsel.cv),
        annonse=kanoniser(foresporsel.annonse),
        nokkelord=(
            None
            if foresporsel.nokkelord is None
            else [kanoniser(n) for n in foresporsel.nokkelord]
        ),
        nokkelord_token=foresporsel.nokkelord_token,
        skrivemodus=foresporsel.skrivemodus,
        klient_id=klient_id,
    )
    return ForbedreSvar.model_validate(resultat)
