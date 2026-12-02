"""Grenser mot misbruk (AD-10, NFR-12): porten `Grenser` og implementasjonene.

Hvert kall til språkmodellen reserverer ett kall for klienten før kallet; en generering
reserverer én generering med `fingeravtrykk("grense", annonse, cv)`. Overskrides en
grense, kastes `GRENSE_TIME` eller `GRENSE_TRINN2`. Tellerne lagrer aldri tekst.

`IngenGrenser` brukes i begge moduser til story 2.5 legger til `MinneGrenser`.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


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
