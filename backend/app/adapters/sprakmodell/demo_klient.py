"""`DemoKlient` (AD-7): språkmodellporten med ferdiginnspilte svar fra testsettet.

Svarene slås opp med fingeravtrykkene i AD-18. Ukjent stillingsannonse gir `BARE_TESTPAR`.
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import ValidationError

from app.adapters.sprakmodell.port import SVARMODELL, NokkelordSvar, Skrivemodus, Trinn2Svar
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testsett
from app.core.feilkoder import AppFeil, Feilkode
from app.core.fingeravtrykk import fingeravtrykk
from app.core.klassifisering import Klassifisert
from app.core.tekst import kanoniser


def nokkelord_nokkel(annonse: str, prompt_versjon: str = PROMPT_VERSJON) -> str:
    return fingeravtrykk("nokkelord", prompt_versjon, kanoniser(annonse))


def generer_nokkel(
    skrivemodus: str, annonse: str, cv: str, prompt_versjon: str = PROMPT_VERSJON
) -> str:
    return fingeravtrykk("generer", prompt_versjon, skrivemodus, kanoniser(annonse), kanoniser(cv))


class DemoKlient:
    def __init__(self, testsett: Testsett, prompt_versjon: str = PROMPT_VERSJON) -> None:
        self._testsett = testsett
        self._prompt_versjon = prompt_versjon

    def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
        data = self._testsett.les_ferdiginnspilt(
            self._prompt_versjon, nokkelord_nokkel(annonse, self._prompt_versjon)
        )
        if data is None:
            raise AppFeil(Feilkode.BARE_TESTPAR, felt="annonse")
        try:
            return NokkelordSvar.model_validate(data)
        except ValidationError:
            # Et innspilt svar med feil form regnes som et svar uten forventet form.
            raise AppFeil(Feilkode.UGYLDIG_SVAR) from None

    def _trinn2(self, skrivemodus: str, annonse: str, cv: str) -> dict | None:
        return self._testsett.les_ferdiginnspilt(
            self._prompt_versjon, generer_nokkel(skrivemodus, annonse, cv, self._prompt_versjon)
        )

    def generer(
        self,
        skrivemodus: Skrivemodus,
        cv: str,
        annonse: str,
        klassifiserte_nokkelord: Sequence[Klassifisert],
    ) -> Trinn2Svar:
        modell = SVARMODELL.get(skrivemodus)
        if modell is None:
            raise AppFeil(Feilkode.UGYLDIG_FORESPORSEL)
        data = self._trinn2(skrivemodus, annonse, cv)
        if data is None:
            raise AppFeil(Feilkode.BARE_TESTPAR)
        try:
            return modell.model_validate(data)
        except ValidationError:
            raise AppFeil(Feilkode.UGYLDIG_SVAR) from None

    def har_svar(self, skrivemodus: Skrivemodus, annonse: str, cv: str) -> bool:
        return self._trinn2(skrivemodus, annonse, cv) is not None
