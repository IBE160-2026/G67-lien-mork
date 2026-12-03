"""Lagringsadapteren: eneste sted som leser og skriver databasen (AD-12).

Hver metode tar alt den trenger som eksplisitte argumenter og åpner sin egen økt
(én transaksjon per kall). Fra story 4.3 tar alle metoder for kontoens innhold
`konto_id` som påkrevd argument og filtrerer på den.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.adapters.lagring.kryptering import Kryptering
from app.adapters.lagring.modeller import Base, Konto
from app.core.feilkoder import AppFeil, Feilkode


# SQLite-meldingen for brudd på at `konto.epost` er unik.
_EPOST_UNIK = "UNIQUE constraint failed: konto.epost"


@dataclass(frozen=True)
class KontoRad:
    """En rad i `KONTO`. `passord_hash` forlater aldri backend."""

    id: str
    epost: str
    passord_hash: str
    samtykke_tid: str
    opprettet: str


def _rad(konto: Konto) -> KontoRad:
    return KontoRad(
        id=konto.id,
        epost=konto.epost,
        passord_hash=konto.passord_hash,
        samtykke_tid=konto.samtykke_tid,
        opprettet=konto.opprettet,
    )


class Lagring:
    def __init__(self, motor: Engine, kryptering: Kryptering) -> None:
        self._motor = motor
        self._okt = sessionmaker(motor, expire_on_commit=False)
        # Brukes av tabellene med innhold (story 4.3).
        self.kryptering = kryptering

    def opprett_tabeller(self) -> None:
        Base.metadata.create_all(self._motor)

    def lukk(self) -> None:
        self._motor.dispose()

    # --- Konto ------------------------------------------------------------------------

    def opprett_konto(
        self,
        *,
        konto_id: str,
        epost: str,
        passord_hash: str,
        samtykke_tid: str,
        opprettet: str,
    ) -> KontoRad:
        """Lagrer en ny konto. `epost` skal allerede ha små bokstaver.

        Finnes adressen fra før (også ved to samtidige registreringer), kastes
        `EPOST_I_BRUK` med felt `epost`."""
        konto = Konto(
            id=konto_id,
            epost=epost,
            passord_hash=passord_hash,
            samtykke_tid=samtykke_tid,
            opprettet=opprettet,
        )
        try:
            with self._okt.begin() as okt:
                okt.add(konto)
        except IntegrityError as feil:
            # Bare brudd på at e-posten er unik betyr «i bruk»; alt annet blir INTERN_FEIL.
            # Unntaksteksten kan inneholde e-postadressen og logges aldri (AD-17).
            if _EPOST_UNIK in str(feil.orig):
                raise AppFeil(Feilkode.EPOST_I_BRUK, felt="epost") from None
            raise
        return _rad(konto)

    def finn_konto_med_epost(self, epost: str) -> KontoRad | None:
        """Kontoen med denne adressen (små bokstaver), eller `None`."""
        with self._okt() as okt:
            konto = okt.scalars(select(Konto).where(Konto.epost == epost)).one_or_none()
            return None if konto is None else _rad(konto)

    def finn_konto_med_id(self, konto_id: str) -> KontoRad | None:
        """Kontoen med denne id-en, eller `None` (f.eks. etter at kontoen er slettet)."""
        with self._okt() as okt:
            konto = okt.get(Konto, konto_id)
            return None if konto is None else _rad(konto)

    def antall_kontoer(self) -> int:
        with self._okt() as okt:
            return okt.scalar(select(func.count()).select_from(Konto)) or 0
