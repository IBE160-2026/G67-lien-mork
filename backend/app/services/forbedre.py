"""Forbedre (trinn 2, AD-20): ett brukstilfelle for `POST /api/forbedre`.

Rekkefølgen er fast: samme løp som analysen fram til klassifiseringen
(`AnalyseService.klassifiser_med_token`: innholdsgrenser → språk → nøkkelord bare med gyldig
token → klassifisering), så `reserver_generering` én gang (gis ikke tilbake ved feil), og
deretter budsjettløkka i `forsok.kall_med_budsjett`: hvert forsøk reserverer ett kall, kaller
`generer` og kontrollerer svaret med `trinn2_kontroll.kontroller` før noe returneres (AD-11).
Tekstene er allerede kanonisert av API-laget.
"""

from __future__ import annotations

from app.adapters.sprakmodell.port import Skrivemodus, Sprakmodell
from app.core.fingeravtrykk import fingeravtrykk
from app.services.analyse import AnalyseService
from app.services.forsok import kall_med_budsjett
from app.services.grenser import Grenser
from app.services.trinn2_kontroll import Trinn2Resultat, kontroller


class ForbedreService:
    """Bygges én gang i `main.py`; ruten får den via `api/avhengigheter.py`."""

    def __init__(self, analyse: AnalyseService, sprakmodell: Sprakmodell, grenser: Grenser) -> None:
        self._analyse = analyse
        self._sprakmodell = sprakmodell
        self._grenser = grenser

    def forbedre(
        self,
        *,
        cv: str,
        annonse: str,
        nokkelord: list[str] | None,
        nokkelord_token: str | None,
        skrivemodus: Skrivemodus,
        klient_id: str,
    ) -> Trinn2Resultat:
        """Én generering for kanoniske tekster. Feil kastes som `AppFeil`."""
        sprak, klassifiserte = self._analyse.klassifiser_med_token(
            cv=cv, annonse=annonse, nokkelord=nokkelord, nokkelord_token=nokkelord_token
        )
        self._grenser.reserver_generering(fingeravtrykk("grense", annonse, cv))

        def forsok() -> Trinn2Resultat:
            self._grenser.reserver_kall(klient_id)
            svar = self._sprakmodell.generer(skrivemodus, cv, annonse, klassifiserte)
            return kontroller(svar, cv, klassifiserte, sprak, annonse)

        return kall_med_budsjett(forsok)
