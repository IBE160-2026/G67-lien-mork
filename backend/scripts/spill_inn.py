"""Spiller inn ekte nøkkelordsvar fra Claude for testsettet (AD-8, story 2.2).

Kjøres fra repo-roten i normal modus, med nøkkelen i `.env`:

    DEMO_MODE=false uv run --directory backend python -m scripts.spill_inn [--bare <id>]

For hvert testpar kalles `AnthropicKlient.hent_nokkelord` én gang med stillingsannonsen
(aldri CV-en). Et svar uten forventet form (`UGYLDIG_SVAR`) får ett nytt forsøk; alle andre
feil stopper innspillingen. Svaret skrives til
`.docs/testdata/ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json` gjennom testsett-adapteren.

Per testpar skrives id, antall nøkkelord og svartid. Nøkkelen, annonsene og teksten i
SDK-unntak skrives aldri ut; ved feil vises bare feilkoden.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Protocol

from app.adapters.sprakmodell.anthropic_klient import (
    MAKS_ORD_PER_NOKKELORD,
    MAKS_TEGN_PER_NOKKELORD,
    AnthropicKlient,
)
from app.adapters.sprakmodell.demo_klient import nokkelord_nokkel
from app.adapters.sprakmodell.port import MAKS_NOKKELORD, NokkelordSvar
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testsett
from app.config import Innstillinger, OppstartFeil, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode

# Ett nytt forsøk, bare for svar uten forventet form (som i AD-20).
MAKS_FORSOK = 2

_STOPPMELDING = {
    Feilkode.INTERN_FEIL: (
        "Kallet ble avvist (INTERN_FEIL). Sjekk nøkkelen, kreditten og modellnavnet."
    ),
    Feilkode.TIDSAVBRUDD: "Kallet tok for lang tid (TIDSAVBRUDD).",
    Feilkode.UGYLDIG_SVAR: (
        "Fikk ikke et brukbart svar to ganger (UGYLDIG_SVAR). Det kan også være "
        "kvote/overbelastning (429/529) eller en nettverksfeil."
    ),
}


class HentNokkelord(Protocol):
    """Det skriptet trenger fra språkmodellen: bare `hent_nokkelord`."""

    def hent_nokkelord(self, annonse: str) -> NokkelordSvar: ...


def _arsak(feil: AppFeil) -> str:
    """Unntaksklassen og HTTP-statusen bak feilen, aldri teksten i unntaket."""
    under = feil.__context__
    if under is None:
        return "svaret hadde ikke forventet form (for eksempel et nøkkelord med over 3 ord)"
    status = getattr(under, "status_code", None)
    return type(under).__name__ + (f", HTTP {status}" if status is not None else "")


def meld_avvist_svar(arsak: str, nokkelord: list[str]) -> None:
    """Skriver hvorfor et svar ble avvist: årsaken, antall nøkkelord og dem som er for lange.

    Nøkkelordene er ord fra stillingsannonsen (testsettets fiktive annonser), aldri CV-tekst."""
    for_lange = [
        n
        for n in nokkelord
        if len(n.split()) > MAKS_ORD_PER_NOKKELORD or len(n) > MAKS_TEGN_PER_NOKKELORD
    ]
    print(
        f"  Avvist svar ({arsak}): {len(nokkelord)} nøkkelord (høyst {MAKS_NOKKELORD}); "
        f"for lange: {for_lange if for_lange else 'ingen'}",
        file=sys.stderr,
    )


def _lag_anthropic_klient(innstillinger: Innstillinger) -> AnthropicKlient:
    assert innstillinger.anthropic_api_key is not None
    return AnthropicKlient(
        api_key=innstillinger.anthropic_api_key,
        modell=innstillinger.modell,
        ved_avvist_svar=meld_avvist_svar,
    )


def _les_argumenter(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.spill_inn",
        description="Spiller inn ekte nøkkelordsvar fra Claude for testsettet.",
    )
    parser.add_argument("--bare", metavar="ID", help="spill inn bare dette testparet")
    return parser.parse_args(argv)


def main(
    argv: list[str],
    *,
    miljo: Mapping[str, str] | None = None,
    env_fil: Path | None = None,
    testsett: Testsett | None = None,
    lag_klient: Callable[[Innstillinger], HentNokkelord] = _lag_anthropic_klient,
    klokke: Callable[[], float] = time.perf_counter,
) -> int:
    args = _les_argumenter(argv)

    try:
        innstillinger = les_innstillinger(miljo=miljo, env_fil=env_fil)
    except OppstartFeil as feil:
        print(str(feil), file=sys.stderr)
        return 1
    if innstillinger.demomodus or innstillinger.anthropic_api_key is None:
        print(
            "Innspillingen krever normal modus med en nøkkel: sett DEMO_MODE=false og "
            "ANTHROPIC_API_KEY (i .env eller i miljøet).",
            file=sys.stderr,
        )
        return 1

    testsett = testsett if testsett is not None else Testsett()
    alle = testsett.alle_testpar()
    if args.bare is not None:
        alle = [p for p in alle if p.id == args.bare]
        if not alle:
            print(f"Fant ikke testparet {args.bare!r}.", file=sys.stderr)
            return 2

    andre = [v for v in testsett.innspilte_versjoner() if v != PROMPT_VERSJON]
    if andre:
        print(
            f"Advarsel: det finnes svar for andre promptversjoner ({', '.join(andre)}). "
            "Slett mappene når innspillingen er ferdig.",
            file=sys.stderr,
        )

    klient = lag_klient(innstillinger)
    print(f"Promptversjon {PROMPT_VERSJON}, modell {innstillinger.modell}")

    for par in alle:
        svar: NokkelordSvar | None = None
        tider: list[float] = []
        siste: AppFeil | None = None
        for _ in range(MAKS_FORSOK):
            start = klokke()
            try:
                svar = klient.hent_nokkelord(par.annonse)
            except AppFeil as feil:
                siste = feil
                tider.append(klokke() - start)
                if feil.kode is Feilkode.UGYLDIG_SVAR:
                    continue
                break
            tider.append(klokke() - start)
            break

        if svar is None:
            assert siste is not None
            melding = _STOPPMELDING.get(siste.kode, f"Kallet feilet ({siste.kode}).")
            print(f"{par.id}: feilet med {siste.kode}. {melding}", file=sys.stderr)
            print(f"Årsak: {_arsak(siste)}", file=sys.stderr)
            print("Innspillingen er stoppet; tidligere svar er beholdt.", file=sys.stderr)
            return 1

        try:
            sti = testsett.skriv_ferdiginnspilt(
                PROMPT_VERSJON, nokkelord_nokkel(par.annonse), svar.model_dump()
            )
        except OSError as feil:
            print(f"{par.id}: kunne ikke skrive svaret ({type(feil).__name__}).", file=sys.stderr)
            return 1
        forsok = ""
        if len(tider) > 1:
            forsok = f" ({len(tider)} forsøk: {', '.join(f'{t:.1f}' for t in tider)} s)"
        print(
            f"{par.id}: {len(svar.nokkelord)} nøkkelord, {tider[-1]:.1f} s{forsok} -> {sti.name}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
