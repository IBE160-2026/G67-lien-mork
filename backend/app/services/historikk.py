"""Historikk (FR-19, AD-12, AD-19): å lagre en analyse og å lagre den på nytt.

`lagre` og `oppdater` gjør det samme i denne rekkefølgen:

1. Navnet: alt mellomrom (også linjeskift og tab) slås sammen til ett mellomrom og fjernes
   først og sist; andre kontrolltegn avvises; det må ha 1–120 tegn (`UGYLDIG_FORESPORSEL`,
   felt `navn`, `detaljer.grunn` `tom`, `for_langt` eller `ugyldig`).
2. Analysen regnes på nytt med `AnalyseService.analyser_med_token`: samme innholdsgrenser og
   språkkontroll som analysen, nøkkelordene bare fra et gyldig token (`NOKKELORD_UGYLDIG`),
   og språkmodellen kalles aldri for nøkkelord. Det som lagres er tjenerens **eget**
   `AnalyseResultat`; score og klassifisering fra klienten tas aldri imot.
3. Trinn 2-teksten (formen til `ForbedreSvar`, valgfri) kontrolleres på nytt: språket må
   være analysens, hver `nokkelord_indeks` må finnes i den nye nøkkelordlisten, og den plane
   teksten i hvert sitat må stå ordrett i CV-en (`sitatkontroll.sitat_i_cv`); ellers
   `SITATKONTROLL_FEILET`. Teksten lagres slik den kom, etter kontrollen.
4. Lagring gjennom lagringsadapteren, som krypterer alt innhold. En lagret CV gjenbrukes
   bare når den tilhører kontoen og teksten er lik `cv`; ellers lages en ny (AD-19).

Tekstene er allerede kanonisert av API-laget. `oppdater` gir `IKKE_FUNNET` når analysen
ikke finnes for kontoen, uten å si om den finnes for en annen.
"""

from __future__ import annotations

import json
import unicodedata
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from app.core.feilkoder import AppFeil, Feilkode
from app.core.sitatkontroll import sitat_i_cv
from app.services.analyse import AnalyseService

MAKS_NAVN = 120


@dataclass(frozen=True)
class AnalyseInnhold:
    """Det lagringsadapteren lagrer for én analyse. `resultat` og `trinn2` er JSON-tekst."""

    navn: str
    cv: str
    annonse: str
    score: int
    resultat: str
    trinn2: str | None
    sprak: str


@dataclass(frozen=True)
class LagretAnalyse:
    id: str
    navn: str
    lagret_cv_id: str


class HistorikkLager(Protocol):
    """Porten mot lagringsadapteren for lagrede analyser."""

    def opprett_analyse(
        self,
        *,
        konto_id: str,
        innhold: AnalyseInnhold,
        foreslatt_cv_id: str | None,
        tid: str,
    ) -> tuple[str, str]: ...

    def oppdater_analyse(
        self,
        *,
        konto_id: str,
        analyse_id: str,
        innhold: AnalyseInnhold,
        foreslatt_cv_id: str | None,
        tid: str,
    ) -> str | None: ...


def _na_utc() -> datetime:
    return datetime.now(UTC)


def _sjekk_navn(navn: str) -> str:
    # Linjeskift, tab og andre mellomrom blir ett mellomrom.
    navn = " ".join(navn.split())
    if any(unicodedata.category(t) in ("Cc", "Cs") for t in navn):
        raise AppFeil(Feilkode.UGYLDIG_FORESPORSEL, felt="navn", detaljer={"grunn": "ugyldig"})
    if not navn:
        raise AppFeil(Feilkode.UGYLDIG_FORESPORSEL, felt="navn", detaljer={"grunn": "tom"})
    if len(navn) > MAKS_NAVN:
        raise AppFeil(Feilkode.UGYLDIG_FORESPORSEL, felt="navn", detaljer={"grunn": "for_langt"})
    return navn


def _sitattekst(sitat: dict[str, Any]) -> str:
    return "".join(d["tekst"] for d in sitat["deler"])


def trinn2_sitater(trinn2: dict[str, Any]) -> Iterator[str]:
    """Den plane teksten i hvert sitat i et trinn 2-svar (formen til `ForbedreSvar`)."""
    for f in trinn2.get("forslag") or []:
        yield _sitattekst(f["sitat"])
    for o in trinn2.get("omskrivinger") or []:
        yield _sitattekst(o["sitat"])
    disposisjon = trinn2.get("brevdisposisjon")
    if disposisjon:
        for punkt in disposisjon["relevant_erfaring"]:
            yield from (_sitattekst(s) for s in punkt["sitater"])
    utkast = trinn2.get("brevutkast")
    if utkast:
        for avsnitt in utkast["avsnitt"]:
            yield from (_sitattekst(s) for s in avsnitt["sitater"])


def trinn2_indekser(trinn2: dict[str, Any]) -> Iterator[int]:
    """Alle `nokkelord_indeks` i et trinn 2-svar."""
    for felt in ("forslag", "omskrivinger", "sporsmal"):
        for element in trinn2.get(felt) or []:
            yield element["nokkelord_indeks"]


def _sjekk_trinn2(trinn2: dict[str, Any], cv: str, sprak: str, antall_nokkelord: int) -> None:
    gyldig = (
        trinn2.get("sprak") == sprak
        and all(0 <= i < antall_nokkelord for i in trinn2_indekser(trinn2))
        and all(sitat_i_cv(s, cv) for s in trinn2_sitater(trinn2))
    )
    if not gyldig:
        raise AppFeil(Feilkode.SITATKONTROLL_FEILET)


def _kompakt_json(verdi: object) -> str:
    return json.dumps(verdi, ensure_ascii=False, separators=(",", ":"))


class HistorikkService:
    """Bygges én gang i `main.py`; rutene får den via `api/avhengigheter.py`."""

    def __init__(
        self,
        analyse: AnalyseService,
        lager: HistorikkLager,
        klokke: Callable[[], datetime] = _na_utc,
    ) -> None:
        self._analyse = analyse
        self._lager = lager
        self._klokke = klokke

    def _innhold(
        self,
        *,
        navn: str,
        cv: str,
        annonse: str,
        nokkelord: list[str] | None,
        nokkelord_token: str | None,
        trinn2: dict[str, Any] | None,
    ) -> AnalyseInnhold:
        navn = _sjekk_navn(navn)
        analyse = self._analyse.analyser_med_token(
            cv=cv, annonse=annonse, nokkelord=nokkelord, nokkelord_token=nokkelord_token
        )
        if trinn2 is not None:
            _sjekk_trinn2(trinn2, analyse.cv, analyse.sprak, len(analyse.nokkelord))
        return AnalyseInnhold(
            navn=navn,
            cv=analyse.cv,
            annonse=analyse.annonse,
            score=analyse.score,
            resultat=_kompakt_json(asdict(analyse)),
            trinn2=None if trinn2 is None else _kompakt_json(trinn2),
            sprak=analyse.sprak,
        )

    def _tid(self) -> str:
        return self._klokke().astimezone(UTC).isoformat()

    def lagre(
        self,
        *,
        konto_id: str,
        navn: str,
        cv: str,
        annonse: str,
        nokkelord: list[str] | None,
        nokkelord_token: str | None,
        lagret_cv_id: str | None = None,
        trinn2: dict[str, Any] | None = None,
    ) -> LagretAnalyse:
        """Lagrer en ny analyse for kontoen (`POST /api/analyser`)."""
        innhold = self._innhold(
            navn=navn,
            cv=cv,
            annonse=annonse,
            nokkelord=nokkelord,
            nokkelord_token=nokkelord_token,
            trinn2=trinn2,
        )
        analyse_id, cv_id = self._lager.opprett_analyse(
            konto_id=konto_id, innhold=innhold, foreslatt_cv_id=lagret_cv_id, tid=self._tid()
        )
        return LagretAnalyse(id=analyse_id, navn=innhold.navn, lagret_cv_id=cv_id)

    def oppdater(
        self,
        *,
        konto_id: str,
        analyse_id: str,
        navn: str,
        cv: str,
        annonse: str,
        nokkelord: list[str] | None,
        nokkelord_token: str | None,
        lagret_cv_id: str | None = None,
        trinn2: dict[str, Any] | None = None,
    ) -> LagretAnalyse:
        """Lagrer en analyse på nytt (`PUT /api/analyser/{id}`); `IKKE_FUNNET` når den
        ikke tilhører kontoen."""
        innhold = self._innhold(
            navn=navn,
            cv=cv,
            annonse=annonse,
            nokkelord=nokkelord,
            nokkelord_token=nokkelord_token,
            trinn2=trinn2,
        )
        cv_id = self._lager.oppdater_analyse(
            konto_id=konto_id,
            analyse_id=analyse_id,
            innhold=innhold,
            foreslatt_cv_id=lagret_cv_id,
            tid=self._tid(),
        )
        if cv_id is None:
            raise AppFeil(Feilkode.IKKE_FUNNET)
        return LagretAnalyse(id=analyse_id, navn=innhold.navn, lagret_cv_id=cv_id)
