"""Grenser mot misbruk (AD-10, NFR-12): porten `Grenser` og implementasjonene.

Hvert kall til språkmodellen reserverer ett kall for klienten før kallet; en generering
reserverer én generering med `fingeravtrykk("grense", annonse, cv)`. Overskrides en
grense, kastes `GRENSE_TIME` eller `GRENSE_TRINN2`. Tellerne lagrer aldri tekst, bare
klientadresser, fingeravtrykk og tidspunkter, og nullstilles ved omstart.

`main.py` velger `MinneGrenser` i normal modus og `IngenGrenser` i demomodus (AD-7);
koden her vet ikke hvilken modus appen kjører i.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Protocol, runtime_checkable

from app.core.feilkoder import AppFeil, Feilkode

MAKS_KALL = 20
MAKS_GENERERINGER = 3
VINDU_SEKUNDER = 3600.0


@runtime_checkable
class Grenser(Protocol):
    def reserver_kall(self, klient_id: str) -> None:
        """Reserverer ett kall til språkmodellen for klienten, eller kaster `GRENSE_TIME`."""
        ...

    def reserver_generering(self, fingeravtrykk: str) -> None:
        """Reserverer én generering for annonse og CV, eller kaster `GRENSE_TRINN2`."""
        ...


class IngenGrenser:
    """Grenser som aldri slår inn (demomodus, AD-7)."""

    def reserver_kall(self, klient_id: str) -> None:
        return None

    def reserver_generering(self, fingeravtrykk: str) -> None:
        return None


class MinneGrenser:
    """Grenser i minnet (normal modus).

    Kall telles per klient i et glidende vindu; genereringer telles per fingeravtrykk
    så lenge prosessen lever. Sjekk og økning skjer atomisk under én lås."""

    def __init__(
        self,
        maks_kall: int = MAKS_KALL,
        maks_genereringer: int = MAKS_GENERERINGER,
        vindu_sekunder: float = VINDU_SEKUNDER,
        klokke: Callable[[], float] = time.monotonic,
    ) -> None:
        if maks_kall < 1 or maks_genereringer < 1:
            raise ValueError("Grensene må være minst 1")
        if vindu_sekunder <= 0:
            raise ValueError("Vinduet må være større enn 0")
        self._maks_kall = maks_kall
        self._maks_genereringer = maks_genereringer
        self._vindu = vindu_sekunder
        self._klokke = klokke
        self._las = threading.Lock()
        self._kall: dict[str, deque[float]] = {}
        self._genereringer: dict[str, deque[float]] = {}

    def reserver_kall(self, klient_id: str) -> None:
        with self._las:
            na = self._klokke()
            grense = na - self._vindu
            # Alle klienter beskjæres, og tomme fjernes, så ordboken ikke vokser over tid.
            for klient in list(self._kall):
                gamle = self._kall[klient]
                while gamle and gamle[0] <= grense:
                    gamle.popleft()
                if not gamle:
                    del self._kall[klient]
            tider = self._kall.setdefault(klient_id, deque())
            if len(tider) >= self._maks_kall:
                raise AppFeil(Feilkode.GRENSE_TIME)
            tider.append(na)

    def reserver_generering(self, fingeravtrykk: str) -> None:
        with self._las:
            tider = self._genereringer.setdefault(fingeravtrykk, deque())
            if len(tider) >= self._maks_genereringer:
                raise AppFeil(Feilkode.GRENSE_TRINN2)
            tider.append(self._klokke())
