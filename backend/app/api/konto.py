"""Konto-rutene (FR-17, FR-18, AD-13).

- `POST /api/konto`: registrering med samtykke. Svaret har bare kontoens id og e-post.
- `POST /api/konto/logg-inn`: setter økt-cookien (JWT, httpOnly, `SameSite=Strict`).
- `POST /api/konto/logg-ut`: sletter cookien.
- `GET /api/konto/meg`: hvem som er innlogget, eller `IKKE_INNLOGGET`.
- `DELETE /api/konto`: sletter kontoen og alt innhold (FR-23) og sletter cookien som
  utlogging gjør. Et gammelt token gir deretter `IKKE_INNLOGGET`.

Rutene leser aldri cookien selv; det gjør bare `hent_konto_id` i `api/avhengigheter.py`.
Cookien har ikke `Secure`-flagget, siden appen bare kjører lokalt på http://localhost
(NFR-9); den må legges til om appen en gang publiseres over https.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response, status

from app.api.avhengigheter import OKT_COOKIE, hent_konto_id, hent_konto_service
from app.api.skjema import FeilSvar, InnloggingForesporsel, KontoForesporsel, KontoSvar, KontoUt
from app.core.tekst import kanoniser
from app.services.konto import OKT_VARIGHET, KontoService

router = APIRouter(prefix="/api")


def _feil(*koder: int) -> dict[int | str, dict[str, Any]]:
    return {kode: {"model": FeilSvar} for kode in koder}


def _cookie_valg() -> dict[str, Any]:
    # Samme sti og flagg ved setting og sletting, så nettleseren sletter riktig cookie.
    return {"path": "/", "httponly": True, "samesite": "strict", "secure": False}


@router.post(
    "/konto",
    status_code=status.HTTP_201_CREATED,
    response_model=KontoSvar,
    responses=_feil(400, 409, 500),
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


@router.post("/konto/logg-inn", response_model=KontoSvar, responses=_feil(400, 401, 500))
def logg_inn(
    foresporsel: InnloggingForesporsel,
    response: Response,
    service: Annotated[KontoService, Depends(hent_konto_service)],
) -> KontoSvar:
    # Passordet kanoniseres ikke (som ved registrering); servicen normaliserer det til NFC.
    konto = service.logg_inn(epost=kanoniser(foresporsel.epost), passord=foresporsel.passord)
    response.set_cookie(
        OKT_COOKIE,
        service.lag_token(konto.id),
        max_age=int(OKT_VARIGHET.total_seconds()),
        **_cookie_valg(),
    )
    return KontoSvar(konto=KontoUt.model_validate(konto))


@router.post(
    "/konto/logg-ut",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=_feil(500),
)
def logg_ut() -> Response:
    # Virker også uten gyldig økt, så en utløpt cookie alltid kan fjernes.
    svar = Response(status_code=status.HTTP_204_NO_CONTENT)
    svar.delete_cookie(OKT_COOKIE, **_cookie_valg())
    return svar


@router.delete(
    "/konto",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=_feil(401, 500),
)
def slett_konto(
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[KontoService, Depends(hent_konto_service)],
) -> Response:
    service.slett_konto(konto_id)
    svar = Response(status_code=status.HTTP_204_NO_CONTENT)
    svar.delete_cookie(OKT_COOKIE, **_cookie_valg())
    return svar


@router.get("/konto/meg", response_model=KontoSvar, responses=_feil(401, 500))
def meg(
    konto_id: Annotated[str, Depends(hent_konto_id)],
    service: Annotated[KontoService, Depends(hent_konto_service)],
) -> KontoSvar:
    return KontoSvar(konto=KontoUt.model_validate(service.hent_konto(konto_id)))
