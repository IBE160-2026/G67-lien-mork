"""Spiller inn ekte svar fra Claude for testsettet (AD-8, story 2.2, 3.2 og 3.3).

Kjøres fra repo-roten i normal modus, med nøkkelen i `.env`:

    DEMO_MODE=false uv run --directory backend python -m scripts.spill_inn [--bare <id>]
    DEMO_MODE=false uv run --directory backend python -m scripts.spill_inn --trinn2 foresla
    DEMO_MODE=false uv run --directory backend python -m scripts.spill_inn --trinn2 skriv_om

Med `--trinn2 <skrivemodus>` spilles `generer` inn i stedet: nøkkelordene klassifiseres med
analyseløpet på de innspilte nøkkelordsvarene, og hvert svar kontrolleres med
`trinn2_kontroll.kontroller` før det skrives. Feilet sitatkontroll eller et svar uten
forventet form får ett nytt forsøk. Svaret skrives under
`fingeravtrykk("generer", PROMPT_VERSJON, skrivemodus, annonse, cv)`. Per testpar skrives id,
antall forslag eller omskrivinger (før og etter kontrollen), for Skriv om også antall avsnitt
og markerte setninger, antall sitater og svartid, aldri CV-tekst.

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
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Protocol, cast

from app.adapters.sprakmodell.anthropic_klient import (
    MAKS_ORD_PER_NOKKELORD,
    MAKS_TEGN_PER_NOKKELORD,
    AnthropicKlient,
)
from app.adapters.sprakmodell.demo_klient import DemoKlient, generer_nokkel, nokkelord_nokkel
from app.adapters.sprakmodell.port import (
    MAKS_NOKKELORD,
    ForeslaSvar,
    NokkelordSvar,
    Skrivemodus,
    Trinn2Svar,
)
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, OppstartFeil, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import Klassifisert
from app.services.analyse import AnalyseService, Sprak
from app.services.grenser import IngenGrenser
from app.services.trinn2_kontroll import kontroller

# Ett nytt forsøk, bare for svar uten forventet form (som i AD-20).
MAKS_FORSOK = 2

_STOPPMELDING = {
    Feilkode.INTERN_FEIL: (
        "Kallet ble avvist (INTERN_FEIL). Sjekk nøkkelen, kreditten og modellnavnet."
    ),
    Feilkode.TIDSAVBRUDD: "Kallet tok for lang tid (TIDSAVBRUDD).",
    Feilkode.SITATKONTROLL_FEILET: (
        "Sitatkontrollen feilet to ganger (SITATKONTROLL_FEILET). Se på promptmalen."
    ),
    Feilkode.UGYLDIG_SVAR: (
        "Fikk ikke et brukbart svar to ganger (UGYLDIG_SVAR). Det kan også være "
        "kvote/overbelastning (429/529) eller en nettverksfeil."
    ),
}


class HentNokkelord(Protocol):
    """Det skriptet trenger fra språkmodellen: `hent_nokkelord`, og `generer` med `--trinn2`."""

    def hent_nokkelord(self, annonse: str) -> NokkelordSvar: ...


class Generer(Protocol):
    def generer(
        self,
        skrivemodus: Skrivemodus,
        cv: str,
        annonse: str,
        klassifiserte_nokkelord: Sequence[Klassifisert],
    ) -> Trinn2Svar: ...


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
        description="Spiller inn ekte svar fra Claude for testsettet.",
    )
    parser.add_argument("--bare", metavar="ID", help="spill inn bare dette testparet")
    parser.add_argument(
        "--trinn2",
        choices=["foresla", "skriv_om"],
        help="spill inn svar fra `generer` for skrivemodusen i stedet for nøkkelord",
    )
    return parser.parse_args(argv)


def main(
    argv: list[str],
    *,
    miljo: Mapping[str, str] | None = None,
    env_fil: Path | None = None,
    testsett: Testsett | None = None,
    lag_klient: Callable[[Innstillinger], HentNokkelord | Generer] = _lag_anthropic_klient,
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

    if args.trinn2 is not None:
        return _spill_inn_trinn2(
            args.trinn2, alle, cast(Generer, klient), testsett, innstillinger, klokke
        )
    klient = cast(HentNokkelord, klient)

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


def _klassifiser(
    par: Testpar, analyse: AnalyseService
) -> tuple[Sprak, list[Klassifisert]] | None:
    """Klassifiserte nøkkelord for testparet med analyseløpet på det innspilte nøkkelordsvaret."""
    try:
        resultat = analyse.analyser(cv=par.cv, annonse=par.annonse, klient_id="spill_inn")
        return analyse.klassifiser_med_token(
            cv=par.cv,
            annonse=par.annonse,
            nokkelord=[n.tekst for n in resultat.nokkelord],
            nokkelord_token=resultat.nokkelord_token,
        )
    except AppFeil as feil:
        print(f"{par.id}: analysen feilet med {feil.kode}.", file=sys.stderr)
        return None


def _antall_sitater(svar: Trinn2Svar) -> int:
    if isinstance(svar, ForeslaSvar):
        return len(svar.forslag) + sum(
            len(p.sitater) for p in svar.brevdisposisjon.relevant_erfaring
        )
    return len(svar.omskrivinger) + sum(len(a.sitater) for a in svar.brevutkast.avsnitt)


def _spill_inn_trinn2(
    skrivemodus: Skrivemodus,
    alle: list[Testpar],
    klient: Generer,
    testsett: Testsett,
    innstillinger: Innstillinger,
    klokke: Callable[[], float],
) -> int:
    # Nøkkelordene kommer fra de innspilte svarene; bare `generer` går til Claude.
    analyse = AnalyseService(DemoKlient(testsett), IngenGrenser(), innstillinger, PROMPT_VERSJON)
    for par in alle:
        klassifisering = _klassifiser(par, analyse)
        if klassifisering is None:
            print("Innspillingen er stoppet; tidligere svar er beholdt.", file=sys.stderr)
            return 1
        sprak, klassifiserte = klassifisering

        svar: Trinn2Svar | None = None
        antall_ut = 0
        markerte = 0
        tider: list[float] = []
        koder: list[str] = []
        siste: AppFeil | None = None
        for _ in range(MAKS_FORSOK):
            start = klokke()
            try:
                kandidat = klient.generer(skrivemodus, par.cv, par.annonse, klassifiserte)
                resultat = kontroller(kandidat, par.cv, klassifiserte, sprak, par.annonse)
            except AppFeil as feil:
                siste = feil
                tider.append(klokke() - start)
                koder.append(str(feil.kode))
                if feil.kode in (Feilkode.UGYLDIG_SVAR, Feilkode.SITATKONTROLL_FEILET):
                    continue
                break
            tider.append(klokke() - start)
            svar = kandidat
            antall_ut = len(resultat.forslag) + len(resultat.omskrivinger)
            if resultat.brevutkast is not None:
                markerte = sum(
                    1
                    for a in resultat.brevutkast.avsnitt
                    for s in a.setninger
                    if s.markert_nokkelord is not None
                )
            break

        if svar is None:
            assert siste is not None
            melding = _STOPPMELDING.get(siste.kode, f"Kallet feilet ({siste.kode}).")
            print(
                f"{par.id}: feilet med {siste.kode} ({', '.join(koder)}). {melding}",
                file=sys.stderr,
            )
            print(f"Årsak: {_arsak(siste)}", file=sys.stderr)
            print("Innspillingen er stoppet; tidligere svar er beholdt.", file=sys.stderr)
            return 1

        try:
            sti = testsett.skriv_ferdiginnspilt(
                PROMPT_VERSJON,
                generer_nokkel(skrivemodus, par.annonse, par.cv),
                svar.model_dump(),
            )
        except OSError as feil:
            print(f"{par.id}: kunne ikke skrive svaret ({type(feil).__name__}).", file=sys.stderr)
            return 1
        forsok = ""
        if len(tider) > 1:
            forsok = (
                f" ({len(tider)} forsøk: {', '.join(koder)}; "
                f"{', '.join(f'{t:.1f}' for t in tider)} s)"
            )
        if isinstance(svar, ForeslaSvar):
            innhold = f"{len(svar.forslag)} forslag ({antall_ut} etter kontrollen)"
        else:
            innhold = (
                f"{len(svar.omskrivinger)} omskrivinger ({antall_ut} etter kontrollen), "
                f"{len(svar.brevutkast.avsnitt)} avsnitt, {markerte} markerte setninger"
            )
        print(
            f"{par.id}: {innhold}, "
            f"{_antall_sitater(svar)} sitater ordrett, {tider[-1]:.1f} s{forsok} -> {sti.name}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
