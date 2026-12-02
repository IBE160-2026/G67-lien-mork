"""Testparene for demoskjermen (AD-8).

Ruten får testsettet som et objekt som oppfyller `TestsettKilde`, slik at `api/` ikke
trenger å importere `adapters/` (AD-3). Uten testsett (normal modus) gir det `IKKE_FUNNET`.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.core.feilkoder import AppFeil, Feilkode


class TestparInfo(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def fagfelt(self) -> str: ...
    @property
    def stillingstittel(self) -> str: ...
    @property
    def sprak(self) -> str: ...
    @property
    def cv(self) -> str: ...
    @property
    def annonse(self) -> str: ...


class TestsettKilde(Protocol):
    def alle_testpar(self) -> Sequence[TestparInfo]: ...


def liste_testpar(testsett: TestsettKilde | None) -> list[TestparInfo]:
    """Testparene sortert på id, uten fasit. Uten testsett: `IKKE_FUNNET`."""
    if testsett is None:
        raise AppFeil(Feilkode.IKKE_FUNNET)
    return sorted(testsett.alle_testpar(), key=lambda par: par.id)
