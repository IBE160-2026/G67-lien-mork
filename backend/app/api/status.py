"""`GET /api/status`: eneste sted frontend leser modusen (AD-7)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_innstillinger, hent_prompt_versjon
from app.api.skjema import StatusSvar
from app.config import Innstillinger

router = APIRouter(prefix="/api")


@router.get("/status", response_model=StatusSvar)
def hent_status(
    innstillinger: Annotated[Innstillinger, Depends(hent_innstillinger)],
    prompt_versjon: Annotated[str, Depends(hent_prompt_versjon)],
) -> StatusSvar:
    return StatusSvar(
        demomodus=innstillinger.demomodus,
        prompt_versjon=prompt_versjon,
        modell=innstillinger.modell,
    )
