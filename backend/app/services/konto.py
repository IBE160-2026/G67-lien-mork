"""Konto (FR-17, AD-13): registrering med samtykke.

`registrer` sjekker i denne rekkefølgen: samtykke (`SAMTYKKE_MANGLER`), e-postens form
(`UGYLDIG_FORESPORSEL`, felt `epost`), passordets lengde (`UGYLDIG_FORESPORSEL`, felt
`passord`: minst 8 tegn og høyst 72 byte i UTF-8, siden bcrypt bruker høyst 72 byte) og om
adressen er i bruk (`EPOST_I_BRUK`, uten forskjell på store og små bokstaver).

Passordet normaliseres til Unicode NFC før sjekk og hashing (og ingenting annet: mellomrom
beholdes), slik at «å» skrevet som ett eller to kodepunkter gir samme hash. Innloggingen
(story 4.2) må bruke `normaliser_passord` på samme måte før `bcrypt.checkpw`. Passordet hashes med bcrypt og lagres aldri
selv; samtykketidspunktet settes fra klokken (UTC). Verken e-post eller passord logges.
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

import bcrypt

from app.core.feilkoder import AppFeil, Feilkode

# Minimum i tegn (det studenten ser), maksimum i byte (det bcrypt bruker).
MIN_PASSORD_TEGN = 8
MAKS_PASSORD_BYTE = 72
# Lengste adresse SMTP godtar. Skjemaet avviser alt over 320 tegn før servicen, og
# kolonnen har plass til 320, så grensen her er den som gjelder.
MAKS_EPOST = 254
BCRYPT_RUNDER = 12

# Én @, noe før den, og et domene med punktum; ingen mellomrom. Mer sjekkes ikke
# (det finnes ingen e-postbekreftelse, FR-17).
_EPOST = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")


class KontoLager(Protocol):
    """Porten mot lagringsadapteren for kontoer."""

    def finn_konto_med_epost(self, epost: str) -> object | None: ...

    def opprett_konto(
        self,
        *,
        konto_id: str,
        epost: str,
        passord_hash: str,
        samtykke_tid: str,
        opprettet: str,
    ) -> object: ...


@dataclass(frozen=True)
class Konto:
    id: str
    epost: str


def _na_utc() -> datetime:
    return datetime.now(UTC)


def normaliser_passord(passord: str) -> str:
    """Passordet slik det sjekkes og hashes: Unicode NFC, ellers uendret. Også for innlogging."""
    return unicodedata.normalize("NFC", passord)


def normaliser_epost(epost: str) -> str:
    """Adressen slik den lagres og slås opp: uten mellomrom rundt og med små bokstaver."""
    return epost.strip().lower()


class KontoService:
    def __init__(
        self,
        lager: KontoLager,
        klokke: Callable[[], datetime] = _na_utc,
        bcrypt_runder: int = BCRYPT_RUNDER,
    ) -> None:
        self._lager = lager
        self._klokke = klokke
        self._runder = bcrypt_runder

    def registrer(self, epost: str, passord: str, samtykke: object) -> Konto:
        if samtykke is not True:
            raise AppFeil(Feilkode.SAMTYKKE_MANGLER)

        epost = normaliser_epost(epost)
        if len(epost) > MAKS_EPOST or not _EPOST.fullmatch(epost):
            raise AppFeil(Feilkode.UGYLDIG_FORESPORSEL, felt="epost", detaljer={"grunn": "ugyldig"})

        passord = normaliser_passord(passord)
        try:
            passord_byte = passord.encode("utf-8")
        except UnicodeEncodeError:
            # Ensomme surrogater kan ikke kodes; passordet kan ikke brukes.
            raise AppFeil(
                Feilkode.UGYLDIG_FORESPORSEL, felt="passord", detaljer={"grunn": "ugyldig"}
            ) from None
        if len(passord) < MIN_PASSORD_TEGN:
            raise AppFeil(
                Feilkode.UGYLDIG_FORESPORSEL, felt="passord", detaljer={"grunn": "for_kort"}
            )
        if len(passord_byte) > MAKS_PASSORD_BYTE:
            raise AppFeil(
                Feilkode.UGYLDIG_FORESPORSEL, felt="passord", detaljer={"grunn": "for_langt"}
            )

        if self._lager.finn_konto_med_epost(epost) is not None:
            raise AppFeil(Feilkode.EPOST_I_BRUK, felt="epost")

        passord_hash = bcrypt.hashpw(passord_byte, bcrypt.gensalt(rounds=self._runder))
        na = self._klokke().astimezone(UTC).isoformat()
        konto_id = str(uuid.uuid4())
        # To samtidige registreringer: lageret kaster `EPOST_I_BRUK` på den andre.
        self._lager.opprett_konto(
            konto_id=konto_id,
            epost=epost,
            passord_hash=passord_hash.decode("ascii"),
            samtykke_tid=na,
            opprettet=na,
        )
        return Konto(id=konto_id, epost=epost)
