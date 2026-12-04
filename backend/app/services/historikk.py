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

Lesing (FR-20, story 4.4): `analyser` gir historikken nyeste først, `analyse` gir
øyeblikksbildet slik det ble lagret (aldri regnet på nytt), og `cver`/`cv` gir kontoens
lagrede CV-er. En id som ikke finnes for kontoen gir `IKKE_FUNNET`, også når den finnes
for en annen konto.

Mine data og sletting (FR-22, FR-23, story 4.6): `mine_data` gir kontoen, alle lagrede CV-er
(med de første 80 tegnene) og alle lagrede analyser. `slett_analyse` sletter én analyse,
`slett_cv` en lagret CV og analysene som bruker den; begge gir `IKKE_FUNNET` når id-en ikke
finnes for kontoen, og da slettes ingenting. Sletting er endelig (ingen myk sletting).

Tilbakevendende gap (FR-21, story 4.5): `tilbakevendende_gap` regnes ut ved lesing fra de
lagrede øyeblikksbildene og lagres aldri. Se funksjonen for reglene.

Demokontoen (FR-27, AD-14, story 4.8): `seed_demokonto` lager kontoen og lagrer analysene
gjennom `HistorikkService.lagre`, samme vei som `POST /api/analyser`.
"""

from __future__ import annotations

import json
import logging
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import ENDELSER, Klassifisering, har_ord, samme_nokkelord
from app.core.sitatkontroll import sitat_i_cv
from app.core.tekst import kanoniser
from app.services.analyse import AnalyseService
from app.services.demo import TestsettKilde
from app.services.forbedre import ForbedreService
from app.services.konto import KontoService
from app.services.trinn2_kontroll import Trinn2Resultat

MAKS_NAVN = 120

# Under appens logger (`seksti_sju`). Bare id-er logges (AD-17).
_logg = logging.getLogger("seksti_sju.historikk")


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


@dataclass(frozen=True)
class AnalyseOversikt:
    """En rad i historikken."""

    id: str
    navn: str
    score: int
    sprak: str
    opprettet: str
    lagret_cv_id: str


@dataclass(frozen=True)
class LagretOyeblikksbilde:
    """En lagret analyse slik den ble lagret: `resultat` er tjenerens `AnalyseResultat` og
    `trinn2` formen til `ForbedreSvar` (eller `None`), begge som JSON-objekter."""

    id: str
    navn: str
    sprak: str
    opprettet: str
    resultat: dict[str, Any]
    trinn2: dict[str, Any] | None
    lagret_cv_id: str


@dataclass(frozen=True)
class LagretCvOversikt:
    """En lagret CV uten tekst."""

    id: str
    sprak: str
    opprettet: str


@dataclass(frozen=True)
class LagretCvMedTekst:
    id: str
    sprak: str
    opprettet: str
    cv: str


@dataclass(frozen=True)
class LagretCvMedUtdrag:
    """En lagret CV i Mine data med de første 80 tegnene av teksten."""

    id: str
    sprak: str
    opprettet: str
    utdrag: str


@dataclass(frozen=True)
class KontoOversikt:
    """Det som er lagret om selve kontoen (passordhashen vises aldri)."""

    epost: str
    samtykke_tid: str
    opprettet: str


@dataclass(frozen=True)
class MineData:
    """Alt som er lagret om kontoen (FR-22)."""

    konto: KontoOversikt
    cver: list[LagretCvMedUtdrag]
    analyser: list[AnalyseOversikt]


@dataclass(frozen=True)
class TilbakevendendeGap:
    """Et nøkkelord som er Ikke funnet i `antall` av kontoens `av` analyser på `sprak`."""

    tekst: str
    sprak: str
    antall: int
    av: int


class _AnalyseListeRad(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def navn(self) -> str: ...
    @property
    def score(self) -> int: ...
    @property
    def sprak(self) -> str: ...
    @property
    def opprettet(self) -> str: ...
    @property
    def lagret_cv_id(self) -> str: ...


class _AnalyseRad(_AnalyseListeRad, Protocol):
    @property
    def resultat(self) -> str: ...
    @property
    def trinn2(self) -> str | None: ...


class _AnalyseResultatRad(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def sprak(self) -> str: ...
    @property
    def resultat(self) -> str: ...


class _CvListeRad(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def sprak(self) -> str: ...
    @property
    def opprettet(self) -> str: ...


class _CvRad(_CvListeRad, Protocol):
    @property
    def cv(self) -> str: ...


class _CvUtdragRad(_CvListeRad, Protocol):
    @property
    def utdrag(self) -> str: ...


class _KontoRad(Protocol):
    @property
    def epost(self) -> str: ...
    @property
    def samtykke_tid(self) -> str: ...
    @property
    def opprettet(self) -> str: ...


class _MineDataRad(Protocol):
    @property
    def konto(self) -> _KontoRad | None: ...
    @property
    def cver(self) -> Sequence[_CvUtdragRad]: ...
    @property
    def analyser(self) -> Sequence[_AnalyseListeRad]: ...


class HistorikkLager(Protocol):
    """Porten mot lagringsadapteren for lagrede analyser."""

    def list_analyser(self, *, konto_id: str) -> Sequence[_AnalyseListeRad]: ...

    def hent_analyse(self, *, konto_id: str, analyse_id: str) -> _AnalyseRad | None: ...

    def list_analyseresultater(self, *, konto_id: str) -> Sequence[_AnalyseResultatRad]: ...

    def list_lagrede_cver(self, *, konto_id: str) -> Sequence[_CvListeRad]: ...

    def hent_lagret_cv(self, *, konto_id: str, lagret_cv_id: str) -> _CvRad | None: ...

    def mine_data(self, *, konto_id: str) -> _MineDataRad: ...

    def slett_analyse(self, *, konto_id: str, analyse_id: str) -> bool: ...

    def slett_lagret_cv(self, *, konto_id: str, lagret_cv_id: str) -> bool: ...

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


def _ikke_funnet(resultat: str) -> list[str] | None:
    """Teksten til hvert nøkkelord som er Ikke funnet i et lagret `AnalyseResultat`, i
    rekkefølgen fra analysen, eller `None` når øyeblikksbildet ikke kan leses. Et enkelt
    nøkkelord uten tekst hoppes over; resten av analysen brukes."""
    try:
        data = json.loads(resultat)
    except ValueError:
        return None
    nokkelord = data.get("nokkelord") if isinstance(data, dict) else None
    if not isinstance(nokkelord, list):
        return None
    return [
        n["tekst"]
        for n in nokkelord
        if isinstance(n, dict)
        and isinstance(n.get("tekst"), str)
        and n.get("klassifisering") == Klassifisering.IKKE_FUNNET
    ]


@dataclass
class _Gruppe:
    """En gruppe av samme nøkkelord. `tekst` er formen fra den nyeste analysen."""

    tekst: str
    former: list[str]
    analyser: set[str]


def _samme_gap(a: str, b: str, sprak: str) -> bool:
    """`samme_nokkelord` uten synonymer. Et nøkkelord uten ord (bare tegn, f.eks. «---») er
    aldri samme nøkkelord etter den regelen, så to slike sammenlignes i stedet på teksten uten
    hensyn til store og små bokstaver."""
    if not har_ord(a) and not har_ord(b):
        return a.strip().casefold() == b.strip().casefold()
    return samme_nokkelord(a, b, sprak, med_synonymer=False)


def _legg_til(grupper: list[_Gruppe], tekst: str, sprak: str, analyse_id: str) -> None:
    """Legger nøkkelordet i gruppene for ett språk. `samme_nokkelord` er ikke transitiv
    («budsjetter» og «budsjettet» er begge samme som «budsjett», men ikke som hverandre), så
    et nøkkelord som er samme som former i flere grupper, slår dem sammen. Gruppene står i
    rekkefølgen de ble laget (nyeste analyse først), så den første beholder teksten."""
    treff = [
        g
        for g in grupper
        if any(_samme_gap(tekst, f, sprak) for f in g.former)
    ]
    if not treff:
        grupper.append(_Gruppe(tekst=tekst, former=[tekst], analyser={analyse_id}))
        return
    forste, *resten = treff
    for g in resten:
        forste.former.extend(f for f in g.former if f not in forste.former)
        forste.analyser |= g.analyser
        grupper.remove(g)
    forste.analyser.add(analyse_id)
    if tekst not in forste.former:
        forste.former.append(tekst)


def finn_tilbakevendende_gap(rader: Sequence[_AnalyseResultatRad]) -> list[TilbakevendendeGap]:
    """Tilbakevendende gap fra lagrede øyeblikksbilder, **nyeste først** (FR-21, AD-5).

    - Per analyse hentes nøkkelordene som er Ikke funnet. Et nøkkelord telles én gang per
      analyse, også om analysen har flere former av det.
    - Nøkkelord sammenlignes bare innenfor samme `sprak`, med
      `samme_nokkelord(a, b, sprak, med_synonymer=False)`: «SQL» og «sql» er samme gap,
      synonymer er det ikke. Et nøkkelord havner i gruppen der det er samme nøkkelord som en
      av formene; treffer det flere grupper, slås de sammen (se `_legg_til`).
    - Bare grupper som finnes i minst to analyser, tas med. `tekst` er formen fra den nyeste
      analysen i gruppen, `av` er antall analyser på det språket.
    - Sortert etter `antall` (størst først), så tekst (uten hensyn til store og små
      bokstaver), så språk.

    En rad med et språk som ikke støttes, eller et øyeblikksbilde som ikke kan leses, hoppes
    over, telles ikke i `av` og logges bare med id-en (AD-17)."""
    grupper: dict[str, list[_Gruppe]] = {}
    av: dict[str, int] = {}
    for rad in rader:
        sprak = rad.sprak
        if sprak not in ENDELSER:
            _logg.warning("analyse=%s har et språk som ikke støttes og telles ikke", rad.id)
            continue
        tekster = _ikke_funnet(rad.resultat)
        if tekster is None:
            _logg.warning("analyse=%s har et øyeblikksbilde som ikke kan leses og telles ikke", rad.id)
            continue
        av[sprak] = av.get(sprak, 0) + 1
        sprakgrupper = grupper.setdefault(sprak, [])
        for tekst in tekster:
            _legg_til(sprakgrupper, tekst, sprak, rad.id)
    gap = [
        TilbakevendendeGap(tekst=g.tekst, sprak=sprak, antall=len(g.analyser), av=av[sprak])
        for sprak, sprakgrupper in grupper.items()
        for g in sprakgrupper
        if len(g.analyser) >= 2
    ]
    return sorted(gap, key=lambda g: (-g.antall, g.tekst.casefold(), g.tekst, g.sprak))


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

    # --- Lesing (FR-20) -------------------------------------------------------------------

    def analyser(self, *, konto_id: str) -> list[AnalyseOversikt]:
        """Kontoens lagrede analyser, nyeste først (`GET /api/analyser`)."""
        return [
            AnalyseOversikt(
                id=r.id,
                navn=r.navn,
                score=r.score,
                sprak=r.sprak,
                opprettet=r.opprettet,
                lagret_cv_id=r.lagret_cv_id,
            )
            for r in self._lager.list_analyser(konto_id=konto_id)
        ]

    def analyse(self, *, konto_id: str, analyse_id: str) -> LagretOyeblikksbilde:
        """Øyeblikksbildet slik det ble lagret (`GET /api/analyser/{id}`); ingenting regnes
        på nytt. `IKKE_FUNNET` når analysen ikke tilhører kontoen."""
        rad = self._lager.hent_analyse(konto_id=konto_id, analyse_id=analyse_id)
        if rad is None:
            raise AppFeil(Feilkode.IKKE_FUNNET)
        try:
            resultat = json.loads(rad.resultat)
            trinn2 = None if rad.trinn2 is None else json.loads(rad.trinn2)
        except ValueError:
            # Et ødelagt øyeblikksbilde; teksten i unntaket kan ha innhold og brukes ikke.
            raise AppFeil(Feilkode.INTERN_FEIL) from None
        if not isinstance(resultat, dict) or not (trinn2 is None or isinstance(trinn2, dict)):
            raise AppFeil(Feilkode.INTERN_FEIL)
        return LagretOyeblikksbilde(
            id=rad.id,
            navn=rad.navn,
            sprak=rad.sprak,
            opprettet=rad.opprettet,
            resultat=resultat,
            trinn2=trinn2,
            lagret_cv_id=rad.lagret_cv_id,
        )

    def tilbakevendende_gap(self, *, konto_id: str) -> list[TilbakevendendeGap]:
        """Nøkkelord som er Ikke funnet i minst to av kontoens lagrede analyser
        (`GET /api/gap`, FR-21). Regnes ut ved hver lesing og lagres aldri."""
        return finn_tilbakevendende_gap(self._lager.list_analyseresultater(konto_id=konto_id))

    def cver(self, *, konto_id: str) -> list[LagretCvOversikt]:
        """Kontoens lagrede CV-er uten tekst, nyeste først (`GET /api/cver`)."""
        return [
            LagretCvOversikt(id=r.id, sprak=r.sprak, opprettet=r.opprettet)
            for r in self._lager.list_lagrede_cver(konto_id=konto_id)
        ]

    def cv(self, *, konto_id: str, lagret_cv_id: str) -> LagretCvMedTekst:
        """Den lagrede CV-en med tekst (`GET /api/cver/{id}`); `IKKE_FUNNET` når den ikke
        tilhører kontoen."""
        rad = self._lager.hent_lagret_cv(konto_id=konto_id, lagret_cv_id=lagret_cv_id)
        if rad is None:
            raise AppFeil(Feilkode.IKKE_FUNNET)
        return LagretCvMedTekst(id=rad.id, sprak=rad.sprak, opprettet=rad.opprettet, cv=rad.cv)

    # --- Mine data og sletting (FR-22, FR-23) -------------------------------------------------

    def mine_data(self, *, konto_id: str) -> MineData:
        """Alt som er lagret om kontoen (`GET /api/mine-data`). Finnes ikke kontoen lenger,
        gir det `IKKE_INNLOGGET`."""
        rad = self._lager.mine_data(konto_id=konto_id)
        if rad.konto is None:
            raise AppFeil(Feilkode.IKKE_INNLOGGET)
        return MineData(
            konto=KontoOversikt(
                epost=rad.konto.epost,
                samtykke_tid=rad.konto.samtykke_tid,
                opprettet=rad.konto.opprettet,
            ),
            cver=[
                LagretCvMedUtdrag(id=c.id, sprak=c.sprak, opprettet=c.opprettet, utdrag=c.utdrag)
                for c in rad.cver
            ],
            analyser=[
                AnalyseOversikt(
                    id=a.id,
                    navn=a.navn,
                    score=a.score,
                    sprak=a.sprak,
                    opprettet=a.opprettet,
                    lagret_cv_id=a.lagret_cv_id,
                )
                for a in rad.analyser
            ],
        )

    def slett_analyse(self, *, konto_id: str, analyse_id: str) -> None:
        """Sletter analysen (`DELETE /api/analyser/{id}`); `IKKE_FUNNET` når den ikke
        tilhører kontoen."""
        if not self._lager.slett_analyse(konto_id=konto_id, analyse_id=analyse_id):
            raise AppFeil(Feilkode.IKKE_FUNNET)
        _logg.info("analyse=%s slettet", analyse_id)

    def slett_cv(self, *, konto_id: str, lagret_cv_id: str) -> None:
        """Sletter den lagrede CV-en og analysene som bruker den (`DELETE /api/cver/{id}`);
        `IKKE_FUNNET` når den ikke tilhører kontoen."""
        if not self._lager.slett_lagret_cv(konto_id=konto_id, lagret_cv_id=lagret_cv_id):
            raise AppFeil(Feilkode.IKKE_FUNNET)
        _logg.info("lagret_cv=%s slettet med analysene som brukte den", lagret_cv_id)


# --- Demokontoen (FR-27, AD-14) -----------------------------------------------------------

# Testparet som analyseres en gang til med litt endret CV, slik at gapene går igjen. De fem
# testparene har ingen nøkkelord som er Ikke funnet felles (se `.logs/edgar-mork/issues.md`,
# story 4.5); sykepleie har flest (9), og alle går igjen i to analyser.
DEMO_RUNDE2_TESTPAR = "03-sykepleie"
# Den nøytrale setningen som legges til CV-en i andre runde. Den nevner ingen nøkkelord.
DEMO_RUNDE2_TILLEGG = "Jeg kan begynne på kort varsel."
_SEED_KLIENT = "demokonto-seed"


def seed_demokonto(
    *,
    konto: KontoService,
    historikk: HistorikkService,
    analyse: AnalyseService,
    forbedre: ForbedreService,
    testsett: TestsettKilde,
    epost: str,
    passord: str,
    trinn2_som_json: Callable[[Trinn2Resultat], dict[str, Any]],
) -> str:
    """Lager demokontoen med historikk og gir kontoens id (FR-27, AD-14). Bare i demomodus.

    Kontoen registreres med samtykke. For hvert testpar (sortert på id) kjøres analysen med de
    ferdiginnspilte nøkkelordene, og resultatet lagres med `HistorikkService.lagre`, samme vei
    som `POST /api/analyser`: analysens egen `cv`/`annonse` (kanonisk), nøkkelordtekstene og
    `nokkelord_token` fra analysen, og `navn` lik testparets stillingstittel, slik frontend
    gjør ved «Lagre». Finnes et ferdiginnspilt Foreslå-svar for paret, lagres det som trinn 2
    i formen `ForbedreSvar.model_dump(mode="json")` (`trinn2_som_json`, gitt av oppsettet).

    Til slutt lagres en andre runde av `DEMO_RUNDE2_TESTPAR` med én nøytral setning lagt til
    CV-en og navnet «<stillingstittel> (runde 2)», samme vei. Testparene har ingen gap felles,
    så det er denne runden som gjør at gap går igjen i Historikk. Andre runde har ikke trinn 2
    (det finnes bare for uendret CV). Feil kastes videre; bare id-er logges (AD-17)."""
    konto_id = konto.registrer(epost, passord, True).id

    def lagre(testpar_id: str, navn: str, cv: str, annonse: str, med_trinn2: bool) -> None:
        resultat = analyse.analyser(cv=cv, annonse=annonse, klient_id=_SEED_KLIENT)
        # Kanonisert som `api/analyser.py` gjør med det klienten sender.
        nokkelord = [kanoniser(n.tekst) for n in resultat.nokkelord]
        trinn2 = None
        if med_trinn2 and not resultat.trinn2_tilgjengelig:
            _logg.warning("demokonto: testpar=%s har ikke Foreslå-svar; lagres uten trinn 2", testpar_id)
        if med_trinn2 and resultat.trinn2_tilgjengelig:
            trinn2 = trinn2_som_json(
                forbedre.forbedre(
                    cv=resultat.cv,
                    annonse=resultat.annonse,
                    nokkelord=nokkelord,
                    nokkelord_token=resultat.nokkelord_token,
                    skrivemodus="foresla",
                    klient_id=_SEED_KLIENT,
                )
            )
        lagret = historikk.lagre(
            konto_id=konto_id,
            navn=kanoniser(navn),
            cv=resultat.cv,
            annonse=resultat.annonse,
            nokkelord=nokkelord,
            nokkelord_token=resultat.nokkelord_token,
            trinn2=trinn2,
        )
        _logg.info("demokonto: analyse=%s lagret", lagret.id)

    testpar = sorted(testsett.alle_testpar(), key=lambda par: par.id)
    runde2 = next((par for par in testpar if par.id == DEMO_RUNDE2_TESTPAR), None)
    if runde2 is None:
        raise ValueError(f"testparet {DEMO_RUNDE2_TESTPAR} mangler")
    for par in testpar:
        lagre(par.id, par.stillingstittel, kanoniser(par.cv), kanoniser(par.annonse), med_trinn2=True)
    lagre(
        runde2.id,
        f"{runde2.stillingstittel} (runde 2)",
        kanoniser(f"{kanoniser(runde2.cv)}\n\n{DEMO_RUNDE2_TILLEGG}"),
        kanoniser(runde2.annonse),
        med_trinn2=False,
    )
    _logg.info("demokonto=%s laget med %d analyser", konto_id, len(testpar) + 1)
    return konto_id
