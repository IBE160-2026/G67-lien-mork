"""Lagrede CV-er (FR-20, AD-19): `GET /api/cver` og `GET /api/cver/{id}`.

Begge krever innlogging (`hent_konto_id`, ellers `IKKE_INNLOGGET`). Listen har ingen tekst;
enkelt-CV-en har teksten, som klienten bruker når studenten analyserer en lagret CV mot en ny
annonse. Trinn 1 og 2 tar aldri imot `lagret_cv_id`. En CV som ikke tilhører kontoen gir
`IKKE_FUNNET`, uten å si om den finnes.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_historikk_service, hent_konto_id
from app.api.skjema import FeilSvar, LagretCvOversiktUt, LagretCvUt
from app.services.historikk import HistorikkService

router = APIRouter(prefix="/api")

_LISTEFEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 500)}
_FEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 404, 500)}


@router.get("/cver", response_model=list[LagretCvOversiktUt], responses=_LISTEFEIL)
def list_cver(
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> list[LagretCvOversiktUt]:
    return [LagretCvOversiktUt.model_validate(c) for c in service.cver(konto_id=konto_id)]


@router.get("/cver/{lagret_cv_id}", response_model=LagretCvUt, responses=_FEIL)
def hent_cv(
    lagret_cv_id: str,
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> LagretCvUt:
    return LagretCvUt.model_validate(service.cv(konto_id=konto_id, lagret_cv_id=lagret_cv_id))
