"""Konto (FR-17, FR-18, AD-13): registrering med samtykke, innlogging og økt-token.

`registrer` sjekker i denne rekkefølgen: samtykke (`SAMTYKKE_MANGLER`), e-postens form
(`UGYLDIG_FORESPORSEL`, felt `epost`), passordets lengde (`UGYLDIG_FORESPORSEL`, felt
`passord`: minst 8 tegn og høyst 72 byte i UTF-8, siden bcrypt bruker høyst 72 byte) og om
adressen er i bruk (`EPOST_I_BRUK`, uten forskjell på store og små bokstaver).

Passordet normaliseres til Unicode NFC før sjekk og hashing (og ingenting annet: mellomrom
beholdes), slik at «å» skrevet som ett eller to kodepunkter gir samme hash. Innloggingen
bruker `normaliser_passord` på samme måte før `bcrypt.checkpw`. Passordet hashes med bcrypt og lagres aldri
selv; samtykketidspunktet settes fra klokken (UTC). Verken e-post eller passord logges.

Innlogging (FR-18): feil adresse, feil passord og ukjent adresse gir alle `FEIL_INNLOGGING`
med samme svar. Ukjent adresse sjekkes mot en stedfortreder-hash med samme kostnad, slik at
svartiden ikke røper om adressen finnes. Økten er en JWT (HS256, `JWT_SECRET`) med
`sub` = konto-id, `iat` og `exp` = `iat` + 7 dager. Utløpet sjekkes mot servicens klokke.
`konto_fra_token` gir kontoen bare når tokenet er gyldig **og** kontoen fortsatt finnes;
ellers `IKKE_INNLOGGET`.

Sletting (FR-23): `slett_konto` sletter kontoen og alt innhold i én transaksjon.

Utlogging sletter bare cookien i nettleseren; tokenet trekkes ikke tilbake på tjeneren.
Et kopiert token gjelder derfor til det utløper (7 dager), eller til kontoen slettes (da
gir `konto_fra_token` `IKKE_INNLOGGET`). Innloggingsforsøk har bevisst ingen grense i v1
(appen er lokal; arkitektur-spinen, Deferred: «Grense på innloggingsruter»).
"""

from __future__ import annotations

import logging
import re
import unicodedata
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

import bcrypt
import jwt

from app.core.feilkoder import AppFeil, Feilkode

# Minimum i tegn (det studenten ser), maksimum i byte (det bcrypt bruker).
MIN_PASSORD_TEGN = 8
MAKS_PASSORD_BYTE = 72
# Lengste adresse SMTP godtar. Skjemaet avviser alt over 320 tegn før servicen, og
# kolonnen har plass til 320, så grensen her er den som gjelder.
MAKS_EPOST = 254
BCRYPT_RUNDER = 12

# Økten (AD-13): JWT med HS256, gyldig i 7 dager.
JWT_ALGORITME = "HS256"
OKT_VARIGHET = timedelta(days=7)

# Under appens logger (`seksti_sju`). Bare id-er logges (AD-17).
_logg = logging.getLogger("seksti_sju.konto")

# Én @, noe før den, og et domene med punktum; ingen mellomrom. Mer sjekkes ikke
# (det finnes ingen e-postbekreftelse, FR-17).
_EPOST = re.compile(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+")


class KontoOppslag(Protocol):
    """Det servicen leser fra en kontorad."""

    @property
    def id(self) -> str: ...

    @property
    def epost(self) -> str: ...

    @property
    def passord_hash(self) -> str: ...


class KontoLager(Protocol):
    """Porten mot lagringsadapteren for kontoer."""

    def finn_konto_med_epost(self, epost: str) -> KontoOppslag | None: ...

    def finn_konto_med_id(self, konto_id: str) -> KontoOppslag | None: ...

    def opprett_konto(
        self,
        *,
        konto_id: str,
        epost: str,
        passord_hash: str,
        samtykke_tid: str,
        opprettet: str,
    ) -> object: ...

    def slett_konto(self, *, konto_id: str) -> bool: ...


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
        jwt_secret: str,
        klokke: Callable[[], datetime] = _na_utc,
        bcrypt_runder: int = BCRYPT_RUNDER,
    ) -> None:
        if not jwt_secret:
            raise ValueError("jwt_secret mangler")
        self._lager = lager
        self._jwt_secret = jwt_secret
        self._klokke = klokke
        self._runder = bcrypt_runder
        # Ukjente adresser sjekkes mot denne, med samme kostnad som ekte hasher. Lages her,
        # så første forsøk med ukjent adresse ikke tar lengre tid enn de neste.
        self._stedfortreder = bcrypt.hashpw(b"seksti-sju-stedfortreder", bcrypt.gensalt(rounds=bcrypt_runder))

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

    # --- Innlogging (FR-18) -------------------------------------------------------------

    def logg_inn(self, epost: str, passord: str) -> Konto:
        """Kontoen når adresse og passord stemmer, ellers `FEIL_INNLOGGING` (alltid likt).

        Det gjøres alltid nøyaktig én bcrypt-sjekk, også når adressen er ukjent eller
        passordet ikke kan brukes (for langt eller ugyldige tegn)."""
        rad = self._lager.finn_konto_med_epost(normaliser_epost(epost))
        hash_ = rad.passord_hash.encode("ascii") if rad is not None else self._stedfortreder

        try:
            passord_byte = normaliser_passord(passord).encode("utf-8")
        except UnicodeEncodeError:
            passord_byte = None
        brukbart = passord_byte is not None and 0 < len(passord_byte) <= MAKS_PASSORD_BYTE
        # bcrypt 5 avviser passord over 72 byte; et slikt passord sjekkes som et tomt.
        try:
            stemmer = bcrypt.checkpw(passord_byte if brukbart else b"", hash_)  # type: ignore[arg-type]
        except ValueError:
            # Ødelagt hash i lagringen: ingen treff, samme svar som feil passord.
            stemmer = False

        if rad is None or not brukbart or not stemmer:
            raise AppFeil(Feilkode.FEIL_INNLOGGING)
        return Konto(id=rad.id, epost=rad.epost)

    def lag_token(self, konto_id: str) -> str:
        """JWT for økten: `sub` = konto-id, `iat` nå, `exp` om 7 dager (AD-13)."""
        na = self._klokke().astimezone(UTC)
        return jwt.encode(
            {"sub": konto_id, "iat": na, "exp": na + OKT_VARIGHET},
            self._jwt_secret,
            algorithm=JWT_ALGORITME,
        )

    def _konto_id_fra_token(self, token: str) -> str:
        try:
            # Tidene sjekkes under, mot servicens klokke.
            innhold = jwt.decode(
                token,
                self._jwt_secret,
                algorithms=[JWT_ALGORITME],
                options={
                    "require": ["sub", "iat", "exp"],
                    "verify_exp": False,
                    "verify_iat": False,
                },
            )
        except jwt.PyJWTError:
            raise AppFeil(Feilkode.IKKE_INNLOGGET) from None
        sub, iat, exp = innhold.get("sub"), innhold.get("iat"), innhold.get("exp")
        if not isinstance(sub, str) or not sub:
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        if not all(isinstance(t, int | float) and not isinstance(t, bool) for t in (iat, exp)):
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        na = self._klokke().timestamp()
        if exp <= na or iat > na + 60:  # type: ignore[operator]
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        return sub

    def konto_fra_token(self, token: str) -> Konto:
        """Kontoen tokenet gjelder, hvis tokenet er gyldig og kontoen finnes; ellers
        `IKKE_INNLOGGET`. En slettet konto har dermed ingen gyldige tokener."""
        rad = self._lager.finn_konto_med_id(self._konto_id_fra_token(token))
        if rad is None:
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        return Konto(id=rad.id, epost=rad.epost)

    def hent_konto(self, konto_id: str) -> Konto:
        """Kontoen med denne id-en, eller `IKKE_INNLOGGET` hvis den ikke finnes lenger."""
        rad = self._lager.finn_konto_med_id(konto_id)
        if rad is None:
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        return Konto(id=rad.id, epost=rad.epost)

    def slett_konto(self, konto_id: str) -> None:
        """Sletter kontoen og alt som er lagret på den (FR-23, `DELETE /api/konto`). Etterpå
        gir et gammelt token `IKKE_INNLOGGET`, siden `konto_fra_token` krever at kontoen
        finnes. Finnes ikke kontoen lenger, gir det `IKKE_INNLOGGET`."""
        if not self._lager.slett_konto(konto_id=konto_id):
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        _logg.info("konto=%s slettet med alt innhold", konto_id)
