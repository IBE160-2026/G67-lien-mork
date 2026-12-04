"""Lagrede analyser (FR-19, FR-20, FR-23, AD-19): `GET`/`POST /api/analyser` og
`GET`/`PUT`/`DELETE /api/analyser/{id}`.

Alle krever innlogging (`hent_konto_id`, ellers `IKKE_INNLOGGET`). Rutene kanoniserer
tekstene og kaller historikkservicen, som regner analysen på nytt og lagrer tjenerens
eget resultat kryptert.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response, status
from pydantic import ValidationError

from app.api.avhengigheter import hent_historikk_service, hent_konto_id
from app.api.skjema import (
    AnalyseOversiktUt,
    FeilSvar,
    LagreAnalyseForesporsel,
    LagretAnalyseSvar,
    LagretAnalyseUt,
)
from app.core.feilkoder import AppFeil, Feilkode
from app.core.tekst import kanoniser
from app.services.historikk import HistorikkService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {
    kode: {"model": FeilSvar} for kode in (400, 401, 404, 422, 500, 502)
}
_LISTEFEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 500)}
_SLETTEFEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 404, 500)}
_LESEFEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 404, 500)}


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


@router.get("/analyser", response_model=list[AnalyseOversiktUt], responses=_LISTEFEIL)
def list_analyser(
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> list[AnalyseOversiktUt]:
    return [AnalyseOversiktUt.model_validate(a) for a in service.analyser(konto_id=konto_id)]


@router.get("/analyser/{analyse_id}", response_model=LagretAnalyseUt, responses=_LESEFEIL)
def hent_analyse(
    analyse_id: str,
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> LagretAnalyseUt:
    bilde = service.analyse(konto_id=konto_id, analyse_id=analyse_id)
    try:
        return LagretAnalyseUt.model_validate(bilde)
    except ValidationError:
        # Øyeblikksbildet passer ikke kontrakten; feilteksten kan ha innhold og logges aldri.
        raise AppFeil(Feilkode.INTERN_FEIL) from None


@router.delete(
    "/analyser/{analyse_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=_SLETTEFEIL,
)
def slett_analyse(
    analyse_id: str,
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> Response:
    """Sletter analysen for godt (FR-23); `IKKE_FUNNET` når den ikke tilhører kontoen."""
    service.slett_analyse(konto_id=konto_id, analyse_id=analyse_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
