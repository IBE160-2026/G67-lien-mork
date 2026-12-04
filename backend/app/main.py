"""Oppsett: bygger appen, tilstanden på `app.state`, feilhandlere og logging.

`lag_app()` er fabrikken; `app` på modulnivå bygges første gang den hentes (slik
Uvicorn gjør med `app.main:app`). Er konfigurasjonen ugyldig, skrives en tydelig
melding til stderr og prosessen avslutter med kode 1.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.adapters.lagring import DatabaseLaast, DatabaseUtilgjengelig, Lagring, apne_lagring
from app.adapters.pdf import PypdfLeser
from app.adapters.sprakmodell.anthropic_klient import AnthropicKlient
from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.port import Sprakmodell
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testsett
from app.api import analyse, analyser, cv, cver, demo, forbedre, gap, konto, mine_data, status
from app.api.skjema import ForbedreSvar
from app.config import DEMO_EPOST, DEMO_PASSORD, Innstillinger, OppstartFeil, les_innstillinger
from app.core.feilkoder import FELT, AppFeil, Feilkode, feilsvar
from app.core.sprak import varm_opp_detektor
from app.logg import LoggMiddleware, merk_feilkode, sett_opp_logging
from app.services.analyse import AnalyseService
from app.services.forbedre import ForbedreService
from app.services.historikk import HistorikkService, seed_demokonto
from app.services.trinn2_kontroll import Trinn2Resultat
from app.services.grenser import Grenser, IngenGrenser, MinneGrenser
from app.services.konto import KontoService
from app.services.pdf import PdfService


def _feilrespons(
    request: Request,
    kode: Feilkode,
    felt: str | None = None,
    detaljer: dict[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    merk_feilkode(request.scope, kode)
    return JSONResponse(
        status_code=kode.status, content=feilsvar(kode, felt, detaljer), headers=headers
    )


async def _handter_app_feil(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppFeil)
    return _feilrespons(request, exc.kode, exc.felt, exc.detaljer)


async def _handter_validering(request: Request, exc: Exception) -> JSONResponse:
    """Pydantic-feil blir `UGYLDIG_FORESPORSEL`. Innsendte verdier og `str(exc)` brukes aldri."""
    assert isinstance(exc, RequestValidationError)
    felter: list[str | None] = []
    for feil in exc.errors():
        loc = feil.get("loc") or ()
        felt = next((d for d in loc if isinstance(d, str) and d in FELT), None)
        if felt not in felter:
            felter.append(felt)
    if not felter:
        felter = [None]
    kode = Feilkode.UGYLDIG_FORESPORSEL
    merk_feilkode(request.scope, kode)
    innhold = {"feil": [feilsvar(kode, felt)["feil"][0] for felt in felter]}
    return JSONResponse(status_code=kode.status, content=innhold)


async def _handter_http(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        kode = Feilkode.IKKE_FUNNET
    elif exc.status_code == 401:
        kode = Feilkode.IKKE_INNLOGGET
    elif exc.status_code >= 500:
        kode = Feilkode.INTERN_FEIL
    else:
        kode = Feilkode.UGYLDIG_FORESPORSEL
    # Hoder som `Allow` (405) og `WWW-Authenticate` (401) sendes videre.
    return _feilrespons(request, kode, headers=exc.headers)


async def _handter_ukjent(request: Request, exc: Exception) -> JSONResponse:
    # Unntaksteksten kan inneholde CV-tekst; den skrives aldri ut (AD-17).
    return _feilrespons(request, Feilkode.INTERN_FEIL)


# Svar med kontoens data (og hvem som er innlogget) skal aldri lagres i mellomlagre.
INGEN_LAGRING_PREFIKS = ("/api/analyser", "/api/cver", "/api/konto", "/api/mine-data", "/api/gap")


class IngenLagringMiddleware:
    """Setter `Cache-Control: no-store` på alle svar under `INGEN_LAGRING_PREFIKS`."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        sti = scope.get("path", "") if scope["type"] == "http" else ""
        if not any(sti == p or sti.startswith(p + "/") for p in INGEN_LAGRING_PREFIKS):
            await self.app(scope, receive, send)
            return

        async def send_med_hode(melding: Message) -> None:
            if melding["type"] == "http.response.start":
                hoder = [(k, v) for k, v in melding.get("headers", []) if k.lower() != b"cache-control"]
                melding["headers"] = [*hoder, (b"cache-control", b"no-store")]
            await send(melding)

        await self.app(scope, receive, send_med_hode)


def _bygg_adaptere(innstillinger: Innstillinger) -> tuple[Testsett | None, Sprakmodell]:
    """Velger adaptere for modusen (AD-7). Bare oppsettet her og `config.py` ser på modusen."""
    if innstillinger.demomodus:
        testsett = Testsett()
        # Leses og sjekkes ved oppstart, slik at et ødelagt testsett ikke først gir 500.
        try:
            har_testpar = bool(testsett.alle_testpar())
        except (OSError, ValueError, KeyError, TypeError):
            har_testpar = False
        if not har_testpar:
            raise OppstartFeil(
                f"Seksti-sju kan ikke starte i demomodus: testsettet i {testsett.rot} "
                "mangler eller er ødelagt."
            )
        return testsett, DemoKlient(testsett)
    # Normal modus: Claude via `AnthropicKlient`. Testsettet finnes ikke, så
    # `GET /api/demo/testpar` gir `IKKE_FUNNET`.
    # `config.py` nekter oppstart i normal modus uten nøkkel (AD-14).
    assert innstillinger.anthropic_api_key is not None
    return None, AnthropicKlient(
        api_key=innstillinger.anthropic_api_key, modell=innstillinger.modell
    )


def _bygg_grenser(innstillinger: Innstillinger) -> Grenser:
    """`IngenGrenser` i demomodus, `MinneGrenser` i normal modus (AD-7, AD-10)."""
    return IngenGrenser() if innstillinger.demomodus else MinneGrenser()


def _bygg_lagring(innstillinger: Innstillinger) -> Lagring:
    """Databasefila for modusen (AD-7, AD-14). I demomodus slettes `demo.db` og lages på nytt."""
    try:
        return apne_lagring(
            innstillinger.database_fil,
            innstillinger.encryption_key,
            ny_fil=innstillinger.demomodus,
        )
    except DatabaseLaast:
        raise OppstartFeil(
            f"Seksti-sju kan ikke starte: {innstillinger.database_fil.name} kunne ikke slettes. "
            "Kjører appen allerede i et annet vindu? Stopp den og prøv igjen."
        ) from None
    except DatabaseUtilgjengelig:
        raise OppstartFeil(
            f"Seksti-sju kan ikke starte: databasen {innstillinger.database_fil.name} kunne ikke "
            "åpnes. Fila kan være ødelagt. Slett den (lagrede kontoer og analyser forsvinner) "
            "og start appen på nytt."
        ) from None


_oppstart_logg = logging.getLogger("seksti_sju.oppstart")


def _trinn2_som_json(resultat: Trinn2Resultat) -> dict[str, Any]:
    """Trinn 2-svaret i formen `POST /api/analyser` tar imot (`ForbedreSvar` som JSON)."""
    return ForbedreSvar.model_validate(resultat).model_dump(mode="json")


def _seed_demokonto(app: FastAPI) -> None:
    """Demokontoen med historikk (FR-27, AD-14). En feil stopper oppstarten med en tydelig
    melding; unntaksteksten brukes ikke, siden den kan ha innhold (AD-17)."""
    try:
        seed_demokonto(
            konto=app.state.konto,
            historikk=app.state.historikk,
            analyse=app.state.analyse,
            forbedre=app.state.forbedre,
            testsett=app.state.testsett,
            epost=DEMO_EPOST,
            passord=DEMO_PASSORD,
            trinn2_som_json=_trinn2_som_json,
        )
    except Exception as exc:
        # Bare typen logges; teksten kan ha innhold fra testsettet (AD-17).
        _oppstart_logg.error("demokontoen kunne ikke lages: %s", type(exc).__name__)
        try:
            app.state.lagring.lukk()
        except Exception:
            pass  # OppstartFeil under er feilen som skal ut.
        raise OppstartFeil(
            "Seksti-sju kan ikke starte i demomodus: demokontoen kunne ikke lages fra "
            "testsettet. Sjekk at testsettet og de ferdiginnspilte svarene er komplette, "
            "og start appen på nytt."
        ) from None


def lag_app(innstillinger: Innstillinger | None = None, lagring: Lagring | None = None) -> FastAPI:
    """Bygger appen. Uten `lagring` åpnes databasefila fra innstillingene.

    I demomodus lages demokontoen (`seed_demokonto`) bare når appen åpnet databasen selv
    (`lagring is None`), som ved vanlig oppstart der `demo.db` nettopp er laget på nytt. Gis
    `lagring`, seedes ingenting. I testene slår `tests/conftest.py` av seedingen for alle
    tester som ikke er merket `demokonto`."""
    if innstillinger is None:
        innstillinger = les_innstillinger()

    sett_opp_logging()

    @asynccontextmanager
    async def levetid(app: FastAPI) -> AsyncIterator[None]:
        yield
        # Ved avslutning: lukk databasetilkoblingene.
        app.state.lagring.lukk()

    app = FastAPI(title="Seksti-sju", version="0.1.0", lifespan=levetid)

    # Tilstand bygges én gang; rutene henter den via api/avhengigheter.py.
    app.state.innstillinger = innstillinger
    app.state.prompt_versjon = PROMPT_VERSJON
    app.state.testsett, app.state.sprakmodell = _bygg_adaptere(innstillinger)
    app.state.grenser = _bygg_grenser(innstillinger)
    app.state.analyse = AnalyseService(
        app.state.sprakmodell, app.state.grenser, innstillinger, PROMPT_VERSJON
    )
    app.state.forbedre = ForbedreService(
        app.state.analyse, app.state.sprakmodell, app.state.grenser
    )
    # PDF-utlesing (AD-22) er lik i begge moduser.
    app.state.pdf = PdfService(PypdfLeser())
    # Lagring (AD-12) og konto (AD-13). Tabellene opprettes her, ved oppstart.
    app.state.lagring = _bygg_lagring(innstillinger) if lagring is None else lagring
    app.state.konto = KontoService(app.state.lagring, innstillinger.jwt_secret)
    # Lagrede analyser (AD-19): regnes på nytt med analyseservicen og lagres kryptert.
    app.state.historikk = HistorikkService(app.state.analyse, app.state.lagring)

    # Språkdetektoren bygges og varmes opp én gang før appen tar imot forespørsler (AD-5).
    varm_opp_detektor()

    # Demokontoen (AD-14): bare i demomodus, og bare i databasen appen nettopp laget.
    if innstillinger.demomodus and lagring is None:
        _seed_demokonto(app)

    app.add_exception_handler(AppFeil, _handter_app_feil)
    app.add_exception_handler(RequestValidationError, _handter_validering)
    app.add_exception_handler(StarletteHTTPException, _handter_http)
    app.add_exception_handler(Exception, _handter_ukjent)
    app.add_middleware(LoggMiddleware)
    # Ytterst, så også svarene loggmiddlewaren lager selv (`INTERN_FEIL`) får hodet.
    app.add_middleware(IngenLagringMiddleware)

    app.include_router(status.router)
    app.include_router(demo.router)
    app.include_router(analyse.router)
    app.include_router(forbedre.router)
    app.include_router(cv.router)
    app.include_router(konto.router)
    app.include_router(analyser.router)
    app.include_router(cver.router)
    app.include_router(gap.router)
    app.include_router(mine_data.router)
    return app


def _skriv_utf8_til_ror() -> None:
    """Når stderr er et rør (f.eks. under `concurrently`), skriv UTF-8 så æøå vises riktig på Windows."""
    try:
        if not sys.stderr.isatty() and hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except (OSError, ValueError):
        pass


def bygg_app_eller_avslutt() -> FastAPI:
    """Bygger appen fra miljøet. Ved `OppstartFeil`: melding til stderr og exit-kode 1."""
    try:
        return lag_app()
    except OppstartFeil as feil:
        _skriv_utf8_til_ror()
        print(str(feil), file=sys.stderr, flush=True)
        raise SystemExit(1) from None


_app: FastAPI | None = None


def __getattr__(navn: str) -> Any:
    # `app` bygges først når den hentes, slik at tester kan importere modulen uten å lese .env.
    global _app
    if navn == "app":
        if _app is None:
            _app = bygg_app_eller_avslutt()
        return _app
    raise AttributeError(f"module {__name__!r} has no attribute {navn!r}")
