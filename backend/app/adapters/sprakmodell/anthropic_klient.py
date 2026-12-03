"""`AnthropicKlient` (AD-6): språkmodellporten mot Claude i normal modus.

Eneste modul i appen som importerer `anthropic`. Klienten lages én gang med
`timeout=30` og `max_retries=0`; nye forsøk styres av `services/forsok.py` (AD-20).

Utfall oversettes til feilkontrakten her: svar uten forventet form og forbigående feil
fra API-et (429, 5xx, overbelastet, tilkobling) gir `UGYLDIG_SVAR`, tidsavbrudd gir
`TIDSAVBRUDD`, og feil nøkkel eller feil i selve forespørselen (400, 401, 403, 404, 422)
gir `INTERN_FEIL`, som ikke prøves på nytt.
Stillingsannonsen, svaret og teksten i SDK-unntak logges aldri og havner aldri i `AppFeil`.

`ANTHROPIC_LOG` må aldri settes i miljøet: da logger SDK-et forespørselskroppene,
og dermed stillingsannonsen.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from typing import Any, Literal

import anthropic
import pydantic

from app.adapters.sprakmodell.port import (
    MAKS_NOKKELORD,
    ForeslaSvar,
    NokkelordSvar,
    Skrivemodus,
    SkrivOmSvar,
    Trinn2Svar,
)
from app.adapters.sprakmodell.prompter import foresla as foresla_prompt
from app.adapters.sprakmodell.prompter import nokkelord as nokkelord_prompt
from app.adapters.sprakmodell.prompter import skriv_om as skriv_om_prompt
from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import Klassifisert
from app.core.sprak import avgjor_sprak

# Satt eksplisitt, slik at `ANTHROPIC_BASE_URL` i miljøet ikke kan sende annonsen et annet sted.
BASE_URL = "https://api.anthropic.com"
TIDSAVBRUDD_SEKUNDER = 30

# Haiku 5.5 tenker som standard, og tenkningen teller mot `max_tokens` (AD-6).
INNSATS_NOKKELORD = "low"
MAKS_TOKENS_NOKKELORD = 4000
INNSATS_GENERER = "low"
MAKS_TOKENS_GENERER = 16000

# Formen et nøkkelordsvar må ha (FR-4). Brudd gir `UGYLDIG_SVAR`.
MAKS_ORD_PER_NOKKELORD = 3
MAKS_TEGN_PER_NOKKELORD = 60

UTEN_FORVENTET_FORM: frozenset[str] = frozenset(
    {"refusal", "max_tokens", "model_context_window_exceeded"}
)

# Promptmalen og svarmodellen per skrivemodus. Begge malene escaper `<` og `>` likt
# (`foresla.noytraliser`), så `_tilbakestill_tekst` gjelder for begge.
GENERER_OPPSETT: dict[str, tuple[Any, type[ForeslaSvar] | type[SkrivOmSvar]]] = {
    "foresla": (foresla_prompt, ForeslaSvar),
    "skriv_om": (skriv_om_prompt, SkrivOmSvar),
}


# Hvorfor et svar ble avvist; gis til `ved_avvist_svar` (bare for feilsøking i innspillingen).
Avvisning = Literal["for_mange", "for_lang", "tom_tittel", "tomt_nokkelord", "tolkefeil"]


def _med_forventet_form(svar: NokkelordSvar) -> NokkelordSvar | Avvisning:
    """Svaret med trimmede verdier, eller årsaken til at det bryter formen."""
    tittel = svar.stillingstittel.strip()
    nokkelord = [n.strip() for n in svar.nokkelord]
    if not tittel:
        return "tom_tittel"
    if len(nokkelord) > MAKS_NOKKELORD:
        return "for_mange"
    for n in nokkelord:
        if not n:
            return "tomt_nokkelord"
        if len(n.split()) > MAKS_ORD_PER_NOKKELORD or len(n) > MAKS_TEGN_PER_NOKKELORD:
            return "for_lang"
    return NokkelordSvar(stillingstittel=tittel, nokkelord=nokkelord)


def _avvisning_fra_valideringsfeil(feil: pydantic.ValidationError) -> tuple[Avvisning, list[str]]:
    """`for_mange` med listen når `nokkelord` er for lang, ellers `tolkefeil` uten liste."""
    for detalj in feil.errors():
        verdi = detalj.get("input")
        if (
            detalj.get("loc") == ("nokkelord",)
            and detalj.get("type") == "too_long"
            and isinstance(verdi, list)
        ):
            return "for_mange", [str(n) for n in verdi]
    return "tolkefeil", []


def _tilbakestill_tekst(verdi: Any) -> Any:
    """Alle strenger i et svar (sitater, råd, disposisjon) med escapingen fra prompten reversert."""
    if isinstance(verdi, str):
        return foresla_prompt.tilbakestill(verdi)
    if isinstance(verdi, list):
        return [_tilbakestill_tekst(v) for v in verdi]
    if isinstance(verdi, dict):
        return {k: _tilbakestill_tekst(v) for k, v in verdi.items()}
    return verdi


class AnthropicKlient:
    """Bygges én gang i `main.py`. `klient` kan gis inn ferdig (testene bruker en falsk)."""

    def __init__(
        self,
        *,
        api_key: str,
        modell: str,
        klient: Any | None = None,
        ved_avvist_svar: Callable[[Avvisning, list[str]], None] | None = None,
    ) -> None:
        """`ved_avvist_svar` får årsaken og nøkkelordlisten fra et svar som ble avvist.
        Bare innspillingsskriptet bruker den, til feilsøking; appen setter den aldri."""
        self._modell = modell
        self._ved_avvist_svar = ved_avvist_svar
        self._klient = (
            klient
            if klient is not None
            else anthropic.Anthropic(
                api_key=api_key,
                base_url=BASE_URL,
                timeout=TIDSAVBRUDD_SEKUNDER,
                max_retries=0,
            )
        )

    def _parse(
        self,
        *,
        max_tokens: int,
        innsats: str,
        system: str,
        brukermelding: str,
        output_format: type[pydantic.BaseModel],
        ved_valideringsfeil: Callable[[pydantic.ValidationError], None] | None = None,
    ) -> pydantic.BaseModel:
        """Ett kall til `messages.parse`, med utfallene oversatt til feilkontrakten.

        Teksten i forespørselen, svaret og SDK-unntakene havner aldri i `AppFeil`."""
        try:
            svar = self._klient.messages.parse(
                model=self._modell,
                max_tokens=max_tokens,
                output_config={"effort": innsats},
                system=system,
                messages=[{"role": "user", "content": brukermelding}],
                output_format=output_format,
            )
        except anthropic.APITimeoutError:
            raise AppFeil(Feilkode.TIDSAVBRUDD) from None
        except (
            anthropic.AuthenticationError,
            anthropic.PermissionDeniedError,
            anthropic.BadRequestError,
            anthropic.NotFoundError,
            anthropic.UnprocessableEntityError,
        ):
            # Feil nøkkel eller feil i forespørselen: et nytt forsøk gir samme svar.
            raise AppFeil(Feilkode.INTERN_FEIL) from None
        except (
            anthropic.APIConnectionError,
            anthropic.APIStatusError,
            anthropic.APIResponseValidationError,
        ):
            raise AppFeil(Feilkode.UGYLDIG_SVAR) from None
        except anthropic.AnthropicError:
            # F.eks. manglende eller ugyldig legitimasjon før forespørselen sendes.
            raise AppFeil(Feilkode.INTERN_FEIL) from None
        except pydantic.ValidationError as feil:
            # Svaret kan ikke tolkes som `output_format`.
            if ved_valideringsfeil is not None:
                ved_valideringsfeil(feil)
            raise AppFeil(Feilkode.UGYLDIG_SVAR) from None
        except json.JSONDecodeError:
            # Bare årsakskoden meldes, aldri teksten i svaret.
            self._meld_avvist("tolkefeil", [])
            raise AppFeil(Feilkode.UGYLDIG_SVAR) from None

        if getattr(svar, "stop_reason", None) in UTEN_FORVENTET_FORM:
            raise AppFeil(Feilkode.UGYLDIG_SVAR)
        resultat = getattr(svar, "parsed_output", None)
        if not isinstance(resultat, output_format):
            raise AppFeil(Feilkode.UGYLDIG_SVAR)
        return resultat

    def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
        # Bare stillingsannonsen går ut; CV-en forlater aldri appen i trinn 1 (NFR-11).
        # Språket avgjøres i kode og sies rett ut, så nøkkelordene ikke oversettes (FR-4).
        try:
            sprak: str | None = avgjor_sprak(annonse, "annonse")
        except AppFeil:
            # Servicen har alt sjekket språket (AD-21); her sendes meldingen uten språklinje.
            sprak = None
        resultat = self._parse(
            max_tokens=MAKS_TOKENS_NOKKELORD,
            innsats=INNSATS_NOKKELORD,
            system=nokkelord_prompt.SYSTEM,
            brukermelding=nokkelord_prompt.lag_brukermelding(annonse, sprak),
            output_format=NokkelordSvar,
            # F.eks. over 15 nøkkelord.
            ved_valideringsfeil=lambda feil: self._meld_avvist(
                *_avvisning_fra_valideringsfeil(feil)
            ),
        )
        assert isinstance(resultat, NokkelordSvar)
        renset = _med_forventet_form(resultat)
        if isinstance(renset, str):
            self._meld_avvist(renset, list(resultat.nokkelord))
            raise AppFeil(Feilkode.UGYLDIG_SVAR)
        return renset

    def _meld_avvist(self, arsak: Avvisning, nokkelord: list[str]) -> None:
        if self._ved_avvist_svar is not None:
            self._ved_avvist_svar(arsak, nokkelord)

    def generer(
        self,
        skrivemodus: Skrivemodus,
        cv: str,
        annonse: str,
        klassifiserte_nokkelord: Sequence[Klassifisert],
    ) -> Trinn2Svar:
        """Alt for skrivemodusen i ett kall. Dette er eneste sted CV-en sendes ut (AD-6).

        Sitatkontrollen gjøres av servicen (`services/trinn2_kontroll.py`), ikke her."""
        oppsett = GENERER_OPPSETT.get(skrivemodus)
        if oppsett is None:
            # Ruten slipper bare gjennom kjente skrivemoduser; dette er en programmeringsfeil.
            raise AppFeil(Feilkode.INTERN_FEIL)
        mal, svarmodell = oppsett
        try:
            sprak: str | None = avgjor_sprak(cv, "cv")
        except AppFeil:
            sprak = None
        resultat = self._parse(
            max_tokens=MAKS_TOKENS_GENERER,
            innsats=INNSATS_GENERER,
            system=mal.SYSTEM,
            brukermelding=mal.lag_brukermelding(cv, annonse, klassifiserte_nokkelord, sprak),
            output_format=svarmodell,
            # Bare årsakskoden meldes (til `spill_inn --trinn2`); aldri CV-tekst.
            ved_valideringsfeil=lambda _feil: self._meld_avvist("tolkefeil", []),
        )
        assert isinstance(resultat, svarmodell)
        # CV-en, annonsen og nøkkelordene ble sendt med `<`/`>` escapet; svaret får dem tilbake.
        return svarmodell.model_validate(_tilbakestill_tekst(resultat.model_dump()))

    def har_svar(self, skrivemodus: Skrivemodus, annonse: str, cv: str) -> bool:
        return True
