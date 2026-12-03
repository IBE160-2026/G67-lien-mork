"""Analysen (AD-21): ett brukstilfelle som setter sammen kjernen og språkmodellporten.

Rekkefølgen er fast: innholdsgrenser → språk for begge tekster → gjenbruk av nøkkelord
(gyldig token) eller `reserver_kall` + `hent_nokkelord` → duplikater fjernes →
klassifisering → score → gap → endring. Tekstene er allerede kanonisert av API-laget.

`nokkelord_token` (AD-9) lages og sjekkes bare her. Formen er
`<base64url(JSON {"stillingstittel": …})>.<hex HMAC-SHA256>` med `JWT_SECRET` som nøkkel,
over JSON av `[fingeravtrykk("nokkelord", PROMPT_VERSJON, annonse), nokkelord, stillingstittel]`.
"""

from __future__ import annotations

import base64
import binascii
import hmac
import json
from dataclasses import dataclass
from typing import Literal

from app.adapters.sprakmodell.port import NokkelordSvar, Sprakmodell
from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.core.fingeravtrykk import fingeravtrykk
from app.core.gapanalyse import gap_indekser
from app.core.klassifisering import (
    Klassifisert,
    Sitat,
    finn_sitat,
    fjern_duplikater,
    har_ord,
    klassifiser_alle,
)
from app.core.score import Fordeling, regn_score
from app.core.sprak import avgjor_sprak
from app.core.tekst import kanoniser
from app.services.forsok import kall_med_budsjett
from app.services.grenser import Grenser

MAKS_ANNONSE = 15_000

# 1–9 nøkkelord gir et svar med denne merknaden (AD-21).
MIN_NOKKELORD = 10
FA_NOKKELORD = "FA_NOKKELORD"

Sprak = Literal["nb", "en"]


@dataclass(frozen=True)
class NokkelordResultat:
    indeks: int
    tekst: str
    klassifisering: str
    sitat: Sitat | None
    synonym: str | None
    annonse_sitat: Sitat | None


@dataclass(frozen=True)
class Endret:
    indeks: int
    fra: str
    til: str


@dataclass(frozen=True)
class Endring:
    forrige_score: int
    ny_score: int
    endrede: list[Endret]


@dataclass(frozen=True)
class Analyse:
    cv: str
    annonse: str
    sprak: Sprak
    stillingstittel: str
    nokkelord: list[NokkelordResultat]
    score: int
    fordeling: Fordeling
    gap: list[int]
    merknader: list[str]
    nokkelord_token: str
    nokkelord_gjenbrukt: bool
    trinn2_tilgjengelig: bool
    endring: Endring | None


def _b64_kod(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_dekod(tekst: str) -> bytes:
    return base64.urlsafe_b64decode(tekst + "=" * (-len(tekst) % 4))


def _kompakt_json(verdi: object) -> bytes:
    return json.dumps(verdi, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class AnalyseService:
    """Bygges én gang i `main.py`; ruten får den via `api/avhengigheter.py`."""

    def __init__(
        self,
        sprakmodell: Sprakmodell,
        grenser: Grenser,
        innstillinger: Innstillinger,
        prompt_versjon: str,
    ) -> None:
        self._sprakmodell = sprakmodell
        self._grenser = grenser
        self._nokkel = innstillinger.jwt_secret.encode("utf-8")
        self._prompt_versjon = prompt_versjon

    # --- Token (AD-9) -------------------------------------------------------------

    def _signatur(self, annonse: str, nokkelord: list[str], stillingstittel: str) -> str:
        melding = _kompakt_json(
            [
                fingeravtrykk("nokkelord", self._prompt_versjon, annonse),
                nokkelord,
                stillingstittel,
            ]
        )
        return hmac.new(self._nokkel, melding, "sha256").hexdigest()

    def lag_token(self, annonse: str, nokkelord: list[str], stillingstittel: str) -> str:
        hode = _b64_kod(_kompakt_json({"stillingstittel": stillingstittel}))
        return f"{hode}.{self._signatur(annonse, nokkelord, stillingstittel)}"

    def sjekk_token(self, token: str, annonse: str, nokkelord: list[str]) -> str | None:
        """Stillingstittelen fra et gyldig token for denne annonsen og listen, ellers None.

        Et ugyldig eller ødelagt token kaster aldri."""
        try:
            hode, signatur = token.split(".")
            data = json.loads(_b64_dekod(hode).decode("utf-8"))
            stillingstittel = data["stillingstittel"]
            if not isinstance(stillingstittel, str):
                return None
            forventet = self._signatur(annonse, nokkelord, stillingstittel)
        except (ValueError, TypeError, KeyError, binascii.Error, UnicodeError, RecursionError):
            return None
        if not hmac.compare_digest(forventet.encode("ascii"), signatur.encode("utf-8")):
            return None
        return stillingstittel

    # --- Analysen ------------------------------------------------------------------

    @staticmethod
    def _sjekk_innholdsgrenser(cv: str, annonse: str) -> None:
        if not annonse.strip():
            raise AppFeil(Feilkode.TOM_TEKST, "annonse")
        if not cv.strip():
            raise AppFeil(Feilkode.TOM_TEKST, "cv")
        if len(annonse) > MAKS_ANNONSE:
            raise AppFeil(Feilkode.ANNONSE_FOR_LANG, "annonse")

    @staticmethod
    def _felles_sprak(cv: str, annonse: str) -> Sprak:
        sprak_annonse = avgjor_sprak(annonse, "annonse")
        sprak_cv = avgjor_sprak(cv, "cv")
        if sprak_cv != sprak_annonse:
            raise AppFeil(
                Feilkode.SPRAK_ULIKT, detaljer={"cv": sprak_cv, "annonse": sprak_annonse}
            )
        return sprak_annonse

    def klassifiser_med_token(
        self,
        *,
        cv: str,
        annonse: str,
        nokkelord: list[str] | None,
        nokkelord_token: str | None,
    ) -> tuple[Sprak, list[Klassifisert]]:
        """Samme løp som analysen fram til klassifiseringen, for trinn 2 (AD-20, AD-21).

        Nøkkelordene tas bare imot med et gyldig token; ellers `NOKKELORD_UGYLDIG`, og
        språkmodellen kalles aldri."""
        self._sjekk_innholdsgrenser(cv, annonse)
        sprak = self._felles_sprak(cv, annonse)
        if (
            nokkelord is None
            or not nokkelord_token
            or self.sjekk_token(nokkelord_token, annonse, nokkelord) is None
        ):
            raise AppFeil(Feilkode.NOKKELORD_UGYLDIG)
        liste = fjern_duplikater(nokkelord, sprak)
        if not liste:
            raise AppFeil(Feilkode.INGEN_NOKKELORD, "annonse")
        return sprak, klassifiser_alle(liste, cv, sprak)

    def _hent_nokkelord(self, annonse: str, klient_id: str) -> NokkelordSvar:
        def forsok() -> NokkelordSvar:
            self._grenser.reserver_kall(klient_id)
            # Bare stillingsannonsen sendes ut; CV-en forlater aldri appen i trinn 1 (NFR-11).
            return self._sprakmodell.hent_nokkelord(annonse)

        return kall_med_budsjett(forsok)

    def analyser(
        self,
        *,
        cv: str,
        annonse: str,
        klient_id: str,
        nokkelord: list[str] | None = None,
        nokkelord_token: str | None = None,
        forrige_cv: str | None = None,
    ) -> Analyse:
        """Hele analysen for kanoniske tekster. Feil kastes som `AppFeil`."""
        self._sjekk_innholdsgrenser(cv, annonse)
        sprak = self._felles_sprak(cv, annonse)

        stillingstittel: str | None = None
        if nokkelord is not None and nokkelord_token:
            stillingstittel = self.sjekk_token(nokkelord_token, annonse, nokkelord)
        gjenbrukt = stillingstittel is not None
        if stillingstittel is not None and nokkelord is not None:
            liste = nokkelord
        else:
            svar = self._hent_nokkelord(annonse, klient_id)
            stillingstittel = kanoniser(svar.stillingstittel)
            # Nøkkelord uten ord (f.eks. «-» eller «/») kan aldri treffe og fjernes.
            liste = [k for k in (kanoniser(n) for n in svar.nokkelord) if har_ord(k)]

        return self._bygg(
            cv=cv,
            annonse=annonse,
            sprak=sprak,
            liste=liste,
            stillingstittel=stillingstittel,
            gjenbrukt=gjenbrukt,
            forrige_cv=forrige_cv,
        )

    def analyser_med_token(
        self,
        *,
        cv: str,
        annonse: str,
        nokkelord: list[str] | None,
        nokkelord_token: str | None,
    ) -> Analyse:
        """Analysen regnet på nytt for lagring (AD-19), bare med nøkkelordene fra et gyldig token.

        Samme løp og samme resultat som `analyser` med gjenbrukte nøkkelord, men et ugyldig
        eller manglende token gir `NOKKELORD_UGYLDIG` i stedet for nye nøkkelord: nøkkelord
        hentes aldri, og ingen grense reserveres."""
        self._sjekk_innholdsgrenser(cv, annonse)
        sprak = self._felles_sprak(cv, annonse)
        stillingstittel = (
            self.sjekk_token(nokkelord_token, annonse, nokkelord)
            if nokkelord is not None and nokkelord_token
            else None
        )
        if stillingstittel is None or nokkelord is None:
            raise AppFeil(Feilkode.NOKKELORD_UGYLDIG)
        return self._bygg(
            cv=cv,
            annonse=annonse,
            sprak=sprak,
            liste=nokkelord,
            stillingstittel=stillingstittel,
            gjenbrukt=True,
            forrige_cv=None,
        )

    def _bygg(
        self,
        *,
        cv: str,
        annonse: str,
        sprak: Sprak,
        liste: list[str],
        stillingstittel: str,
        gjenbrukt: bool,
        forrige_cv: str | None,
    ) -> Analyse:
        """Klassifisering → score → gap → endring for en kjent nøkkelordliste."""
        liste = fjern_duplikater(liste, sprak)
        if not liste:
            raise AppFeil(Feilkode.INGEN_NOKKELORD, "annonse")

        klassifisert = klassifiser_alle(liste, cv, sprak)
        resultat = regn_score(klassifisert)
        endring = None
        if forrige_cv:
            endring = self._endring(forrige_cv, liste, sprak, klassifisert, resultat.score)

        return Analyse(
            cv=cv,
            annonse=annonse,
            sprak=sprak,
            stillingstittel=stillingstittel,
            nokkelord=[
                NokkelordResultat(
                    indeks=i,
                    tekst=k.tekst,
                    klassifisering=k.klassifisering.value,
                    sitat=k.sitat,
                    synonym=k.synonym,
                    annonse_sitat=finn_sitat(k.tekst, annonse, sprak),
                )
                for i, k in enumerate(klassifisert)
            ],
            score=resultat.score,
            fordeling=resultat.fordeling,
            gap=gap_indekser(klassifisert),
            merknader=[FA_NOKKELORD] if len(liste) < MIN_NOKKELORD else [],
            nokkelord_token=self.lag_token(annonse, liste, stillingstittel),
            nokkelord_gjenbrukt=gjenbrukt,
            # Trinn 2 er tilgjengelig når begge skrivemodusene kan svare (AD-7, FR-26).
            trinn2_tilgjengelig=(
                self._sprakmodell.har_svar("foresla", annonse, cv)
                and self._sprakmodell.har_svar("skriv_om", annonse, cv)
            ),
            endring=endring,
        )

    @staticmethod
    def _endring(
        forrige_cv: str,
        liste: list[str],
        sprak: Sprak,
        klassifisert: list[Klassifisert],
        ny_score: int,
    ) -> Endring:
        """Forrige CV klassifiseres mot samme liste; språket i den sjekkes ikke."""
        forrige = klassifiser_alle(liste, forrige_cv, sprak)
        return Endring(
            forrige_score=regn_score(forrige).score,
            ny_score=ny_score,
            endrede=[
                Endret(indeks=i, fra=f.klassifisering.value, til=n.klassifisering.value)
                for i, (f, n) in enumerate(zip(forrige, klassifisert, strict=True))
                if f.klassifisering != n.klassifisering
            ],
        )
