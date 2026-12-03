"""Lagrede analyser (FR-19, AD-19): `POST /api/analyser` og `PUT /api/analyser/{id}`.

Begge krever innlogging (`hent_konto_id`, ellers `IKKE_INNLOGGET`). Rutene kanoniserer
tekstene og kaller historikkservicen, som regner analysen på nytt og lagrer tjenerens
eget resultat kryptert.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, status

from app.api.avhengigheter import hent_historikk_service, hent_konto_id
from app.api.skjema import FeilSvar, LagreAnalyseForesporsel, LagretAnalyseSvar
from app.core.tekst import kanoniser
from app.services.historikk import HistorikkService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {
    kode: {"model": FeilSvar} for kode in (400, 401, 404, 422, 500, 502)
}


def _felter(foresporsel: LagreAnalyseForesporsel) -> dict[str, Any]:
    return {
        "navn": kanoniser(foresporsel.navn),
        "cv": kanoniser(foresporsel.cv),
        "annonse": kanoniser(foresporsel.annonse),
        "nokkelord": [kanoniser(n) for n in foresporsel.nokkelord],
        "nokkelord_token": foresporsel.nokkelord_token,
        "lagret_cv_id": foresporsel.lagret_cv_id,
        "trinn2": None if foresporsel.trinn2 is None else foresporsel.trinn2.model_dump(mode="json"),
    }


@router.post(
    "/analyser",
    status_code=status.HTTP_201_CREATED,
    response_model=LagretAnalyseSvar,
    responses=_FEIL,
)
def lagre_analyse(
    foresporsel: LagreAnalyseForesporsel,
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> LagretAnalyseSvar:
    lagret = service.lagre(konto_id=konto_id, **_felter(foresporsel))
    return LagretAnalyseSvar.model_validate(lagret)


@router.put("/analyser/{analyse_id}", response_model=LagretAnalyseSvar, responses=_FEIL)
def oppdater_analyse(
    analyse_id: str,
    foresporsel: LagreAnalyseForesporsel,
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> LagretAnalyseSvar:
    lagret = service.oppdater(konto_id=konto_id, analyse_id=analyse_id, **_felter(foresporsel))
    return LagretAnalyseSvar.model_validate(lagret)
