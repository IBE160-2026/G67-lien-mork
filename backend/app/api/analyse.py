"""`POST /api/analyse` (AD-21): kanoniserer tekstene og kaller analyseservicen."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_analyse_service, hent_klient_id
from app.api.skjema import AnalyseForesporsel, AnalyseResultat, FeilSvar
from app.core.tekst import kanoniser
from app.services.analyse import AnalyseService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {
    status: {"model": FeilSvar} for status in (400, 422, 429, 500, 502, 504)
}


@router.post("/analyse", response_model=AnalyseResultat, responses=_FEIL)
def analyser(
    foresporsel: AnalyseForesporsel,
    service: Annotated[AnalyseService, Depends(hent_analyse_service)],
    klient_id: Annotated[str, Depends(hent_klient_id)],
) -> AnalyseResultat:
    analyse = service.analyser(
        cv=kanoniser(foresporsel.cv),
        annonse=kanoniser(foresporsel.annonse),
        klient_id=klient_id,
        nokkelord=(
            None
            if foresporsel.nokkelord is None
            else [kanoniser(n) for n in foresporsel.nokkelord]
        ),
        nokkelord_token=foresporsel.nokkelord_token,
        forrige_cv=None if foresporsel.forrige_cv is None else kanoniser(foresporsel.forrige_cv),
    )
    return AnalyseResultat.model_validate(analyse)
