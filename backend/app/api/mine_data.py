"""Mine data (FR-22): `GET /api/mine-data`.

Krever innlogging (`hent_konto_id`, ellers `IKKE_INNLOGGET`). Svaret har kontoen, alle
lagrede CV-er (med de første 80 tegnene) og alle lagrede analyser; antallet er det samme
som antallet rader i databasen. Sletting gjøres med `DELETE /api/analyser/{id}`,
`DELETE /api/cver/{id}` og `DELETE /api/konto`.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_historikk_service, hent_konto_id
from app.api.skjema import FeilSvar, MineDataUt
from app.services.historikk import HistorikkService

router = APIRouter(prefix="/api")

_FEIL: dict[int | str, dict[str, Any]] = {kode: {"model": FeilSvar} for kode in (401, 500)}


@router.get("/mine-data", response_model=MineDataUt, responses=_FEIL)
def mine_data(
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[HistorikkService, Depends(hent_historikk_service)],
) -> MineDataUt:
    return MineDataUt.model_validate(service.mine_data(konto_id=konto_id))
