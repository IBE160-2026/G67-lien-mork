"""Forespørselslogg uten persondata (AD-17).

Loggen skriver bare metode, rute, status, varighet og feilkode. Innhold i forespørsler
og svar, spørrestrenger og unntakstekst skrives aldri. Ukjente unntak fanges her og
blir `INTERN_FEIL`, slik at verken Starlette eller Uvicorn skriver ut en traceback med
innhold fra forespørselen.
"""

from __future__ import annotations

import json
import logging
import sys
import time
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.feilkoder import Feilkode, feilsvar

LOGGER_NAVN = "seksti_sju"
logger = logging.getLogger(LOGGER_NAVN)

# Nøkkelen feilhandlerne bruker i `request.state` for å fortelle loggen hvilken kode som ble sendt.
FEILKODE_STATE = "feilkode"

# Logges i stedet for stien når ingen rute traff.
UKJENT_RUTE = "<ukjent>"


def sett_opp_logging() -> None:
    """Gir loggeren én håndterer mot stderr. Trygg å kalle flere ganger."""
    logger.setLevel(logging.INFO)
    if not any(getattr(h, "_seksti_sju", False) for h in logger.handlers):
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        handler._seksti_sju = True  # type: ignore[attr-defined]
        logger.addHandler(handler)


def merk_feilkode(scope: Scope, kode: Feilkode) -> None:
    """Lagrer feilkoden for forespørselen slik at loggmiddlewaren kan skrive den."""
    scope.setdefault("state", {})[FEILKODE_STATE] = str(kode)


def _rute(scope: Scope) -> str:
    """Rutemønsteret (f.eks. `/api/analyser/{id}`). Ukjente stier kan inneholde brukerdata og logges aldri."""
    route = scope.get("route")
    mal = getattr(route, "path", None)
    if isinstance(mal, str):
        return mal
    return UKJENT_RUTE


class LoggMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()
        status: dict[str, Any] = {"kode": 500, "startet": False}

        async def send_med_status(message: Message) -> None:
            if message["type"] == "http.response.start":
                status["kode"] = message["status"]
                status["startet"] = True
            await send(message)

        try:
            await self.app(scope, receive, send_med_status)
        except Exception:  # noqa: BLE001 - unntaksteksten skal aldri ut
            merk_feilkode(scope, Feilkode.INTERN_FEIL)
            if not status["startet"]:
                await _send_intern_feil(send_med_status)
        finally:
            varighet_ms = round((time.perf_counter() - start) * 1000)
            feilkode = scope.get("state", {}).get(FEILKODE_STATE, "-")
            logger.info(
                "metode=%s rute=%s status=%s varighet_ms=%s feilkode=%s",
                scope.get("method", "-"),
                _rute(scope),
                status["kode"],
                varighet_ms,
                feilkode,
            )


async def _send_intern_feil(send: Send) -> None:
    kode = Feilkode.INTERN_FEIL
    kropp = json.dumps(feilsvar(kode)).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": kode.status,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(kropp)).encode("ascii")),
            ],
        }
    )
    await send({"type": "http.response.body", "body": kropp})
