"""Tilbakevendende gap (FR-21): `GET /api/gap`.

Krever innlogging (`hent_konto_id`, ellers `IKKE_INNLOGGET`). Gapene regnes ut av
historikkservicen fra kontoens lagrede øyeblikksbilder ved hver lesing og lagres aldri.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_historikk_service, hent_konto_id
from app.api.skjema import FeilSvar, GapSvar, TilbakevendendeGapUt
from app.services.historikk import HistorikkService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 500)}


@router.get("/gap", response_model=GapSvar, responses=_FEIL)
def tilbakevendende_gap(
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> GapSvar:
    gap = service.tilbakevendende_gap(konto_id=konto_id)
    return GapSvar(gap=[TilbakevendendeGapUt.model_validate(g) for g in gap])
