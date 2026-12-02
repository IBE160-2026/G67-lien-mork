"""Testdobler for analysen: en spion-port for språkmodellen og en tellende grense."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.adapters.sprakmodell.port import NokkelordSvar, Sprakmodell, Trinn2Svar
from app.core.feilkoder import AppFeil


class SpionPort:
    """Registrerer alle kall til `hent_nokkelord`.

    Kaster først feilene i `feil` (én per kall), og svarer deretter med `svar`, eller
    med den indre porten når `svar` er None."""

    def __init__(
        self,
        svar: NokkelordSvar | None = None,
        *,
        indre: Sprakmodell | None = None,
        feil: Sequence[AppFeil] = (),
    ) -> None:
        self.svar = svar
        self.indre = indre
        self.feil = list(feil)
        self.kall: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def hent_nokkelord(self, *args: Any, **kwargs: Any) -> NokkelordSvar:
        self.kall.append((args, kwargs))
        if self.feil:
            raise self.feil.pop(0)
        if self.svar is not None:
            return self.svar
        assert self.indre is not None
        return self.indre.hent_nokkelord(*args, **kwargs)

    def generer(self, *args: Any, **kwargs: Any) -> Trinn2Svar:
        raise AssertionError("generer skal ikke kalles i trinn 1")

    def har_svar(self, skrivemodus: Any, annonse: str, cv: str) -> bool:
        return self.indre.har_svar(skrivemodus, annonse, cv) if self.indre else False


class TellendeGrenser:
    def __init__(self) -> None:
        self.kall: list[str] = []
        self.genereringer: list[str] = []

    def reserver_kall(self, klient_id: str) -> None:
        self.kall.append(klient_id)

    def reserver_generering(self, fingeravtrykk: str) -> None:
        self.genereringer.append(fingeravtrykk)
