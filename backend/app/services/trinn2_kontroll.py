"""Kontroll av svaret fra `generer` før noe vises (AD-11, FR-12–FR-15, SM-2).

`kontroller` gjør et rått svar fra porten om til data i formen til `api.skjema.ForbedreSvar`
(dataklasser; ruten konverterer med `model_validate`). Rekkefølgen er fast:

1. Hvert sitat skal stå ordrett i CV-en, ellers `SITATKONTROLL_FEILET` (prøves på nytt av
   `forsok.kall_med_budsjett`).
2. Forslag og omskrivinger forkastes når indeksen er ugyldig eller viser til et nøkkelord
   som er Ikke funnet, eller når teksten nevner et nøkkelord som er Ikke funnet.
   Omskrivinger forkastes også når de er lik sitatet (mellomrom normalisert, punktum på
   slutten ignorert), når sitatet alt er skrevet om tidligere i svaret (den første beholdes),
   eller når den omskrevne teksten har et tall (sifferfølge) som verken står i CV-en eller i
   stillingsannonsen.
3. Teksten i brevutkastet og brevdisposisjonen deles i setninger (`dele_setninger`), og hver
   setning får `markert_nokkelord`: det første nøkkelordet (i nøkkelordenes rekkefølge) som er
   Ikke funnet og som setningen nevner, ellers None. Ingenting i brevet forkastes. Et avsnitt
   eller erfaringspunkt uten noen setning er et svar uten forventet form (`UGYLDIG_SVAR`).
4. Spørsmål lages for nøkkelord som er Ikke funnet (`core/sporsmal.py`).
5. Sitatene gjøres om til segmenter med nøkkelordet uthevet der det står.

Også lagring (Epic 4) kontrollerer trinn 2-tekst på nytt gjennom denne funksjonen.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.adapters.sprakmodell.port import ForeslaSvar, SkrivOmSvar, Trinn2Svar
from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import Klassifisering, Klassifisert, Sitat, uthev
from app.core.sitatkontroll import (
    dele_setninger,
    nevnte_ikke_funnet,
    normaliser_mellomrom,
    sitat_i_cv,
)
from app.core.sporsmal import Sporsmal, lag_sporsmal

Sprak = Literal["nb", "en"]
Skrivemodus = Literal["foresla", "skriv_om"]


@dataclass(frozen=True)
class ForslagUt:
    nokkelord_indeks: int
    sitat: Sitat
    rad: str


@dataclass(frozen=True)
class OmskrivingUt:
    nokkelord_indeks: int
    sitat: Sitat
    omskrevet: str


@dataclass(frozen=True)
class Setning:
    """`markert_nokkelord`: det første nøkkelordet som er Ikke funnet og som setningen nevner."""

    tekst: str
    markert_nokkelord: str | None


@dataclass(frozen=True)
class ErfaringspunktUt:
    setninger: list[Setning]
    sitater: list[Sitat]


@dataclass(frozen=True)
class BrevdisposisjonUt:
    innledning: list[Setning]
    motivasjon: list[Setning]
    relevant_erfaring: list[ErfaringspunktUt]
    avslutning: list[Setning]


@dataclass(frozen=True)
class AvsnittUt:
    setninger: list[Setning]
    sitater: list[Sitat]


@dataclass(frozen=True)
class BrevutkastUt:
    avsnitt: list[AvsnittUt]


@dataclass(frozen=True)
class Trinn2Resultat:
    skrivemodus: Skrivemodus
    sprak: Sprak
    forslag: list[ForslagUt]
    sporsmal: list[Sporsmal]
    brevdisposisjon: BrevdisposisjonUt | None
    omskrivinger: list[OmskrivingUt]
    brevutkast: BrevutkastUt | None


def _alle_sitater(svar: Trinn2Svar) -> list[str]:
    if isinstance(svar, ForeslaSvar):
        return [f.sitat for f in svar.forslag] + [
            s for p in svar.brevdisposisjon.relevant_erfaring for s in p.sitater
        ]
    return [o.sitat for o in svar.omskrivinger] + [
        s for a in svar.brevutkast.avsnitt for s in a.sitater
    ]


class _Kontroll:
    def __init__(self, cv: str, klassifiserte: Sequence[Klassifisert], sprak: Sprak) -> None:
        self.cv = cv
        self.klassifiserte = list(klassifiserte)
        self.sprak = sprak
        self.ikke_funnet = [
            k.tekst for k in self.klassifiserte if k.klassifisering == Klassifisering.IKKE_FUNNET
        ]
        # Slik nøkkelordene står i CV-en: selve nøkkelordet, og synonymet ved Delvis treff.
        self.funnet_former = [
            [k.tekst] + ([k.synonym] if k.synonym else [])
            for k in self.klassifiserte
            if k.klassifisering != Klassifisering.IKKE_FUNNET
        ]

    def gyldig_indeks(self, indeks: int) -> bool:
        return (
            0 <= indeks < len(self.klassifiserte)
            and self.klassifiserte[indeks].klassifisering != Klassifisering.IKKE_FUNNET
        )

    def nevner_ikke_funnet(self, tekst: str) -> bool:
        return bool(nevnte_ikke_funnet(tekst, self.ikke_funnet, self.sprak))

    def markert(self, tekst: str) -> str | None:
        """Det første nøkkelordet som er Ikke funnet og som teksten nevner, ellers None."""
        nevnte = nevnte_ikke_funnet(tekst, self.ikke_funnet, self.sprak)
        return nevnte[0] if nevnte else None

    def setninger(self, tekster: Sequence[str]) -> list[Setning]:
        """Tekstene delt i setninger, hver med `markert_nokkelord`."""
        return [
            Setning(tekst=s, markert_nokkelord=self.markert(s))
            for tekst in tekster
            for s in dele_setninger(tekst)
        ]

    def minst_en_setning(self, tekster: Sequence[str]) -> list[Setning]:
        setninger = self.setninger(tekster)
        if not setninger:
            raise AppFeil(Feilkode.UGYLDIG_SVAR)
        return setninger

    def sitat_for(self, sitat: str, indeks: int) -> Sitat:
        k = self.klassifiserte[indeks]
        former = [k.tekst] + ([k.synonym] if k.synonym else [])
        return uthev(normaliser_mellomrom(sitat), former, self.sprak)

    def brevsitat(self, sitat: str) -> Sitat:
        former = [f for gruppe in self.funnet_former for f in gruppe]
        return uthev(normaliser_mellomrom(sitat), former, self.sprak)


def _foresla(svar: ForeslaSvar, k: _Kontroll) -> tuple[list[ForslagUt], BrevdisposisjonUt]:
    forslag = [
        ForslagUt(f.nokkelord_indeks, k.sitat_for(f.sitat, f.nokkelord_indeks), f.rad)
        for f in svar.forslag
        if k.gyldig_indeks(f.nokkelord_indeks) and not k.nevner_ikke_funnet(f.rad)
    ]
    d = svar.brevdisposisjon
    disposisjon = BrevdisposisjonUt(
        innledning=k.setninger(d.innledning),
        motivasjon=k.setninger(d.motivasjon),
        relevant_erfaring=[
            ErfaringspunktUt(
                setninger=k.minst_en_setning([p.tekst]),
                sitater=[k.brevsitat(s) for s in p.sitater],
            )
            for p in d.relevant_erfaring
        ],
        avslutning=k.setninger(d.avslutning),
    )
    return forslag, disposisjon


_TALL = re.compile(r"\d+")


def _uten_sluttpunktum(tekst: str) -> str:
    tekst = normaliser_mellomrom(tekst)
    return tekst[:-1].rstrip() if tekst.endswith(".") else tekst


def _skriv_om(
    svar: SkrivOmSvar, k: _Kontroll, annonse: str
) -> tuple[list[OmskrivingUt], BrevutkastUt]:
    kjente_tall = set(_TALL.findall(k.cv)) | set(_TALL.findall(annonse))
    brukte_sitater: set[str] = set()
    omskrivinger: list[OmskrivingUt] = []
    for o in svar.omskrivinger:
        if not k.gyldig_indeks(o.nokkelord_indeks) or k.nevner_ikke_funnet(o.omskrevet):
            continue
        sitat = normaliser_mellomrom(o.sitat)
        if _uten_sluttpunktum(o.omskrevet) == _uten_sluttpunktum(o.sitat):
            continue  # uendret tekst er ingen omskriving
        if sitat in brukte_sitater:
            continue  # samme CV-tekst skrevet om to ganger; den første beholdes
        if not set(_TALL.findall(o.omskrevet)) <= kjente_tall:
            continue  # tall som verken står i CV-en eller annonsen
        brukte_sitater.add(sitat)
        omskrivinger.append(
            OmskrivingUt(o.nokkelord_indeks, k.sitat_for(o.sitat, o.nokkelord_indeks), o.omskrevet)
        )
    # En streng fra modellen kan ha flere setninger; markeringen gjelder hver setning.
    avsnitt = [
        AvsnittUt(
            setninger=k.minst_en_setning(a.setninger),
            sitater=[k.brevsitat(s) for s in a.sitater],
        )
        for a in svar.brevutkast.avsnitt
    ]
    return omskrivinger, BrevutkastUt(avsnitt=avsnitt)


def kontroller(
    svar: Trinn2Svar,
    cv: str,
    klassifiserte: Sequence[Klassifisert],
    sprak: Sprak,
    annonse: str = "",
) -> Trinn2Resultat:
    """Kontrollerer svaret fra `generer` mot den kanoniske CV-en og klassifiseringen.

    `annonse` brukes bare til tallregelen for omskrivinger; uten den må tallene stå i CV-en.

    Kaster `AppFeil(SITATKONTROLL_FEILET)` hvis ett eneste sitat ikke står ordrett i CV-en."""
    if not all(sitat_i_cv(s, cv) for s in _alle_sitater(svar)):
        raise AppFeil(Feilkode.SITATKONTROLL_FEILET)

    k = _Kontroll(cv, klassifiserte, sprak)
    sporsmal = lag_sporsmal(k.klassifiserte)
    if isinstance(svar, ForeslaSvar):
        forslag, disposisjon = _foresla(svar, k)
        return Trinn2Resultat("foresla", sprak, forslag, sporsmal, disposisjon, [], None)
    omskrivinger, brevutkast = _skriv_om(svar, k, annonse)
    return Trinn2Resultat("skriv_om", sprak, [], sporsmal, None, omskrivinger, brevutkast)
