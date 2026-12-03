"""Avhengigheter for rutene. Rutene får tilstand fra `app.state` bare herfra (AD-3)."""

from typing import Annotated

from fastapi import Depends, Request

from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.services.analyse import AnalyseService
from app.services.demo import TestsettKilde
from app.services.forbedre import ForbedreService
from app.services.historikk import HistorikkService
from app.services.konto import KontoService
from app.services.pdf import PdfService

# Brukes når forespørselen ikke har klientadresse (f.eks. i enkelte testklienter).
UKJENT_KLIENT = "ukjent"

# Cookien med økt-tokenet (AD-13). Settes og slettes i `api/konto.py`, leses bare her.
OKT_COOKIE = "seksti_sju_okt"


def hent_innstillinger(request: Request) -> Innstillinger:
    return request.app.state.innstillinger


def hent_prompt_versjon(request: Request) -> str:
    return request.app.state.prompt_versjon


def hent_testsett(request: Request) -> TestsettKilde | None:
    """Testsettet i demomodus; `None` i normal modus."""
    return request.app.state.testsett


def hent_klient_id(request: Request) -> str:
    """Klientens adresse for grensene (AD-10). Videresendingshoder leses aldri."""
    return request.client.host if request.client else UKJENT_KLIENT


def hent_analyse_service(request: Request) -> AnalyseService:
    service = request.app.state.analyse
    if service is None:
        # Bygges alltid i `main.py`; vern mot en app satt opp uten service.
        raise AppFeil(Feilkode.INTERN_FEIL)
    return service


def hent_forbedre_service(request: Request) -> ForbedreService:
    service = request.app.state.forbedre
    if service is None:
        raise AppFeil(Feilkode.INTERN_FEIL)
    return service


def hent_pdf_service(request: Request) -> PdfService:
    service = request.app.state.pdf
    if service is None:
        raise AppFeil(Feilkode.INTERN_FEIL)
    return service


def hent_konto_service(request: Request) -> KontoService:
    service = request.app.state.konto
    if service is None:
        raise AppFeil(Feilkode.INTERN_FEIL)
    return service


def hent_historikk_service(request: Request) -> HistorikkService:
    service = request.app.state.historikk
    if service is None:
        raise AppFeil(Feilkode.INTERN_FEIL)
    return service


def hent_konto_id(
    request: Request,
    service: Annotated[KontoService, Depends(hent_konto_service)],
) -> str:
    """Den innloggede kontoens id (AD-13). Eneste sted som leser økt-cookien.

    Tokenet må være gyldig (signatur med `JWT_SECRET`, ikke utløpt) og kontoen må
    fortsatt finnes i lagringen; ellers `IKKE_INNLOGGET`."""
    token = request.cookies.get(OKT_COOKIE)
    if not token:
        raise AppFeil(Feilkode.IKKE_INNLOGGET)
    return service.konto_fra_token(token).id
