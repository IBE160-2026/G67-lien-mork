"""Lagringsadapteren: eneste sted som leser og skriver databasen (AD-12).

Hver metode tar alt den trenger som eksplisitte argumenter og åpner sin egen økt
(én transaksjon per kall). Alle metoder for kontoens innhold (lagrede CV-er og analyser)
tar `konto_id` som påkrevd argument og filtrerer på den; det finnes ingen henting på id
alene, og en rad som tilhører en annen konto oppfører seg som om den ikke fantes.

Innholdet krypteres her, rett før det skrives, og dekrypteres når det leses; resten av
appen ser bare klartekst.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Protocol

from cryptography.fernet import InvalidToken
from sqlalchemy import Engine, delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.lagring.kryptering import Kryptering
from app.adapters.lagring.modeller import Analyse, Base, Konto, LagretCv
from app.core.feilkoder import AppFeil, Feilkode


# Under appens logger (`seksti_sju`), så meldingene går til samme håndterer. Bare id-er logges.
_logg = logging.getLogger("seksti_sju.lagring")

# SQLite-meldingen for brudd på at `konto.epost` er unik.
_EPOST_UNIK = "UNIQUE constraint failed: konto.epost"
# SQLite-meldingen for brudd på en fremmednøkkel (f.eks. kontoen er slettet underveis).
_FREMMEDNOKKEL = "FOREIGN KEY constraint failed"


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


@dataclass(frozen=True)
class LagretCvRad:
    """En lagret CV, dekryptert."""

    id: str
    konto_id: str
    cv: str
    sprak: str
    opprettet: str


@dataclass(frozen=True)
class AnalyseRad:
    """En lagret analyse, dekryptert. `resultat` og `trinn2` er JSON-tekst."""

    id: str
    konto_id: str
    lagret_cv_id: str
    navn: str
    annonse: str
    score: int
    resultat: str
    trinn2: str | None
    sprak: str
    opprettet: str
    endret: str


@dataclass(frozen=True)
class AnalyseListeRad:
    """En lagret analyse i historikken: bare navn og score er dekryptert."""

    id: str
    lagret_cv_id: str
    navn: str
    score: int
    sprak: str
    opprettet: str


@dataclass(frozen=True)
class AnalyseResultatRad:
    """Øyeblikksbildet til en lagret analyse for tilbakevendende gap (FR-21): bare
    analyseresultatet er dekryptert (JSON-tekst)."""

    id: str
    sprak: str
    opprettet: str
    resultat: str


@dataclass(frozen=True)
class LagretCvListeRad:
    """En lagret CV i listen, uten tekst."""

    id: str
    sprak: str
    opprettet: str


@dataclass(frozen=True)
class LagretCvUtdragRad:
    """En lagret CV i Mine data: de første `UTDRAG_TEGN` tegnene av teksten, dekryptert."""

    id: str
    sprak: str
    opprettet: str
    utdrag: str


@dataclass(frozen=True)
class MineDataRad:
    """Alt som er lagret om en konto (FR-22). `konto` er `None` når kontoen ikke finnes."""

    konto: KontoRad | None
    cver: list[LagretCvUtdragRad]
    analyser: list[AnalyseListeRad]


# Lengden på CV-utdraget i Mine data.
UTDRAG_TEGN = 80


class AnalyseInnhold(Protocol):
    """Det som lagres for én analyse (`services.historikk.AnalyseInnhold`). Alt unntatt
    `sprak` krypteres; `cv` lagres i `LAGRET_CV`."""

    @property
    def navn(self) -> str: ...
    @property
    def cv(self) -> str: ...
    @property
    def annonse(self) -> str: ...
    @property
    def score(self) -> int: ...
    @property
    def resultat(self) -> str: ...
    @property
    def trinn2(self) -> str | None: ...
    @property
    def sprak(self) -> str: ...


class Lagring:
    def __init__(self, motor: Engine, kryptering: Kryptering) -> None:
        self._motor = motor
        self._okt = sessionmaker(motor, expire_on_commit=False)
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

    # --- Lagrede CV-er og analyser (AD-12, AD-19) -------------------------------------

    @contextmanager
    def _skriv_for_konto(self) -> Iterator[Session]:
        """Én transaksjon for kontoens innhold. Finnes ikke kontoen lenger (brudd på
        fremmednøkkelen `konto_id`), gir det `IKKE_INNLOGGET`, ikke `INTERN_FEIL`."""
        try:
            with self._okt.begin() as okt:
                yield okt
        except IntegrityError as feil:
            if _FREMMEDNOKKEL in str(feil.orig):
                raise AppFeil(Feilkode.IKKE_INNLOGGET) from None
            raise

    def _cv_for_analyse(
        self,
        okt: Session,
        *,
        konto_id: str,
        cv: str,
        sprak: str,
        kandidater: list[str | None],
        tid: str,
    ) -> str:
        """Id-en til den lagrede CV-en analysen skal peke på.

        Kandidatene prøves i rekkefølge; en gjenbrukes bare når raden tilhører kontoen og den
        dekrypterte teksten er lik `cv`. Passer ingen, lages en ny `LAGRET_CV`-rad (AD-19)."""
        for kandidat in dict.fromkeys(k for k in kandidater if k is not None):
            rad = okt.scalars(
                select(LagretCv).where(LagretCv.id == kandidat, LagretCv.konto_id == konto_id)
            ).one_or_none()
            if rad is not None and self.kryptering.dekrypter(rad.cv_kryptert) == cv:
                return rad.id
        ny = LagretCv(
            id=str(uuid.uuid4()),
            konto_id=konto_id,
            cv_kryptert=self.kryptering.krypter(cv),
            sprak=sprak,
            opprettet=tid,
        )
        okt.add(ny)
        okt.flush()
        return ny.id

    def _skriv_innhold(self, analyse: Analyse, innhold: AnalyseInnhold) -> None:
        k = self.kryptering
        analyse.navn_kryptert = k.krypter(innhold.navn)
        analyse.annonse_kryptert = k.krypter(innhold.annonse)
        analyse.score_kryptert = k.krypter(str(innhold.score))
        analyse.resultat_kryptert = k.krypter(innhold.resultat)
        analyse.trinn2_kryptert = None if innhold.trinn2 is None else k.krypter(innhold.trinn2)
        analyse.sprak = innhold.sprak

    def opprett_analyse(
        self,
        *,
        konto_id: str,
        innhold: AnalyseInnhold,
        foreslatt_cv_id: str | None,
        tid: str,
    ) -> tuple[str, str]:
        """Lagrer en ny analyse (og eventuelt en ny lagret CV) i én transaksjon.

        Gir `(analyse_id, lagret_cv_id)`."""
        with self._skriv_for_konto() as okt:
            cv_id = self._cv_for_analyse(
                okt,
                konto_id=konto_id,
                cv=innhold.cv,
                sprak=innhold.sprak,
                kandidater=[foreslatt_cv_id],
                tid=tid,
            )
            analyse = Analyse(
                id=str(uuid.uuid4()),
                konto_id=konto_id,
                lagret_cv_id=cv_id,
                opprettet=tid,
                endret=tid,
            )
            self._skriv_innhold(analyse, innhold)
            okt.add(analyse)
            return analyse.id, cv_id

    def oppdater_analyse(
        self,
        *,
        konto_id: str,
        analyse_id: str,
        innhold: AnalyseInnhold,
        foreslatt_cv_id: str | None,
        tid: str,
    ) -> str | None:
        """Skriver over en lagret analyse og gir id-en til den lagrede CV-en den nå peker på,
        eller `None` når analysen ikke finnes for denne kontoen.

        Den foreslåtte CV-en prøves først, deretter analysens egen, så en ny lagring av samme
        CV ikke gir en ny rad. Peker analysen på en annen CV etterpå, slettes den gamle i samme
        transaksjon når ingen analyse bruker den lenger."""
        with self._skriv_for_konto() as okt:
            analyse = okt.scalars(
                select(Analyse).where(Analyse.id == analyse_id, Analyse.konto_id == konto_id)
            ).one_or_none()
            if analyse is None:
                return None
            gammel_cv_id = analyse.lagret_cv_id
            analyse.lagret_cv_id = self._cv_for_analyse(
                okt,
                konto_id=konto_id,
                cv=innhold.cv,
                sprak=innhold.sprak,
                kandidater=[foreslatt_cv_id, gammel_cv_id],
                tid=tid,
            )
            self._skriv_innhold(analyse, innhold)
            analyse.endret = tid
            if analyse.lagret_cv_id != gammel_cv_id:
                okt.flush()
                i_bruk = okt.scalar(
                    select(func.count())
                    .select_from(Analyse)
                    .where(Analyse.konto_id == konto_id, Analyse.lagret_cv_id == gammel_cv_id)
                )
                if not i_bruk:
                    okt.execute(
                        delete(LagretCv).where(
                            LagretCv.id == gammel_cv_id, LagretCv.konto_id == konto_id
                        )
                    )
            return analyse.lagret_cv_id

    def hent_analyse(self, *, konto_id: str, analyse_id: str) -> AnalyseRad | None:
        """Den lagrede analysen, dekryptert, eller `None` (også når den er en annen kontos)."""
        with self._okt() as okt:
            a = okt.scalars(
                select(Analyse).where(Analyse.id == analyse_id, Analyse.konto_id == konto_id)
            ).one_or_none()
            if a is None:
                return None
            k = self.kryptering
            return AnalyseRad(
                id=a.id,
                konto_id=a.konto_id,
                lagret_cv_id=a.lagret_cv_id,
                navn=k.dekrypter(a.navn_kryptert),
                annonse=k.dekrypter(a.annonse_kryptert),
                score=int(k.dekrypter(a.score_kryptert)),
                resultat=k.dekrypter(a.resultat_kryptert),
                trinn2=None if a.trinn2_kryptert is None else k.dekrypter(a.trinn2_kryptert),
                sprak=a.sprak,
                opprettet=a.opprettet,
                endret=a.endret,
            )

    def list_analyser(self, *, konto_id: str) -> list[AnalyseListeRad]:
        """Kontoens lagrede analyser, nyeste først (`opprettet`), med navn og score dekryptert.

        Analyseresultatet og trinn 2-teksten dekrypteres ikke her; de hentes med
        `hent_analyse`. En rad der navn eller score ikke kan dekrypteres, hoppes over og logges
        bare med id-en (AD-17)."""
        with self._okt() as okt:
            rader = okt.scalars(
                select(Analyse)
                .where(Analyse.konto_id == konto_id)
                .order_by(Analyse.opprettet.desc(), Analyse.id)
            ).all()
            k = self.kryptering
            liste: list[AnalyseListeRad] = []
            for a in rader:
                try:
                    navn = k.dekrypter(a.navn_kryptert)
                    score = int(k.dekrypter(a.score_kryptert))
                except (InvalidToken, ValueError):
                    _logg.warning("analyse=%s kunne ikke dekrypteres og vises ikke", a.id)
                    continue
                liste.append(
                    AnalyseListeRad(
                        id=a.id,
                        lagret_cv_id=a.lagret_cv_id,
                        navn=navn,
                        score=score,
                        sprak=a.sprak,
                        opprettet=a.opprettet,
                    )
                )
            return liste

    def list_analyseresultater(self, *, konto_id: str) -> list[AnalyseResultatRad]:
        """Analyseresultatet til hver av kontoens lagrede analyser, nyeste først (`opprettet`).

        Bare kolonnene som trengs hentes, og bare resultatet dekrypteres (ikke CV, annonse,
        navn eller trinn 2-tekst). En rad som ikke kan dekrypteres, hoppes over og logges bare
        med id-en (AD-17)."""
        with self._okt() as okt:
            rader = okt.execute(
                select(Analyse.id, Analyse.sprak, Analyse.opprettet, Analyse.resultat_kryptert)
                .where(Analyse.konto_id == konto_id)
                .order_by(Analyse.opprettet.desc(), Analyse.id)
            ).all()
        liste: list[AnalyseResultatRad] = []
        for analyse_id, sprak, opprettet, resultat_kryptert in rader:
            try:
                resultat = self.kryptering.dekrypter(resultat_kryptert)
            except (InvalidToken, ValueError):
                _logg.warning("analyse=%s kunne ikke dekrypteres og telles ikke", analyse_id)
                continue
            liste.append(
                AnalyseResultatRad(id=analyse_id, sprak=sprak, opprettet=opprettet, resultat=resultat)
            )
        return liste

    def list_lagrede_cver(self, *, konto_id: str) -> list[LagretCvListeRad]:
        """Kontoens lagrede CV-er, nyeste først, uten tekst (ingenting dekrypteres)."""
        with self._okt() as okt:
            rader = okt.scalars(
                select(LagretCv)
                .where(LagretCv.konto_id == konto_id)
                .order_by(LagretCv.opprettet.desc(), LagretCv.id)
            ).all()
            return [LagretCvListeRad(id=r.id, sprak=r.sprak, opprettet=r.opprettet) for r in rader]

    def hent_lagret_cv(self, *, konto_id: str, lagret_cv_id: str) -> LagretCvRad | None:
        """Den lagrede CV-en, dekryptert, eller `None` (også når den er en annen kontos)."""
        with self._okt() as okt:
            rad = okt.scalars(
                select(LagretCv).where(LagretCv.id == lagret_cv_id, LagretCv.konto_id == konto_id)
            ).one_or_none()
            if rad is None:
                return None
            return LagretCvRad(
                id=rad.id,
                konto_id=rad.konto_id,
                cv=self.kryptering.dekrypter(rad.cv_kryptert),
                sprak=rad.sprak,
                opprettet=rad.opprettet,
            )

    def antall_lagrede_cver(self, *, konto_id: str) -> int:
        with self._okt() as okt:
            return (
                okt.scalar(
                    select(func.count()).select_from(LagretCv).where(LagretCv.konto_id == konto_id)
                )
                or 0
            )

    def antall_analyser(self, *, konto_id: str) -> int:
        with self._okt() as okt:
            return (
                okt.scalar(
                    select(func.count()).select_from(Analyse).where(Analyse.konto_id == konto_id)
                )
                or 0
            )

    # --- Mine data og sletting (FR-22, FR-23, AD-12) ------------------------------------

    def list_lagrede_cver_med_utdrag(self, *, konto_id: str) -> list[LagretCvUtdragRad]:
        """Kontoens lagrede CV-er, nyeste først, med de første `UTDRAG_TEGN` tegnene av
        teksten. En CV som ikke kan dekrypteres, vises med tomt utdrag (så den fortsatt kan
        slettes) og logges bare med id-en (AD-17)."""
        with self._okt() as okt:
            rader = okt.scalars(
                select(LagretCv)
                .where(LagretCv.konto_id == konto_id)
                .order_by(LagretCv.opprettet.desc(), LagretCv.id)
            ).all()
        liste: list[LagretCvUtdragRad] = []
        for r in rader:
            try:
                utdrag = self.kryptering.dekrypter(r.cv_kryptert)[:UTDRAG_TEGN]
            except (InvalidToken, ValueError):
                _logg.warning("lagret_cv=%s kunne ikke dekrypteres og vises uten utdrag", r.id)
                utdrag = ""
            liste.append(
                LagretCvUtdragRad(id=r.id, sprak=r.sprak, opprettet=r.opprettet, utdrag=utdrag)
            )
        return liste

    def mine_data(self, *, konto_id: str) -> MineDataRad:
        """Kontoraden, kontoens lagrede CV-er (med utdrag) og lagrede analyser (FR-22)."""
        return MineDataRad(
            konto=self.finn_konto_med_id(konto_id),
            cver=self.list_lagrede_cver_med_utdrag(konto_id=konto_id),
            analyser=self.list_analyser(konto_id=konto_id),
        )

    def slett_analyse(self, *, konto_id: str, analyse_id: str) -> bool:
        """Sletter analysen i én transaksjon. `False` når den ikke finnes for kontoen."""
        with self._okt.begin() as okt:
            svar = okt.execute(
                delete(Analyse).where(Analyse.id == analyse_id, Analyse.konto_id == konto_id)
            )
            return svar.rowcount > 0

    def slett_lagret_cv(self, *, konto_id: str, lagret_cv_id: str) -> bool:
        """Sletter den lagrede CV-en og analysene som bruker den, i én transaksjon (analysene
        først, siden de peker på CV-en). `False` når CV-en ikke finnes for kontoen; da slettes
        ingenting."""
        with self._okt.begin() as okt:
            finnes = okt.scalar(
                select(func.count())
                .select_from(LagretCv)
                .where(LagretCv.id == lagret_cv_id, LagretCv.konto_id == konto_id)
            )
            if not finnes:
                return False
            okt.execute(
                delete(Analyse).where(
                    Analyse.lagret_cv_id == lagret_cv_id, Analyse.konto_id == konto_id
                )
            )
            okt.execute(
                delete(LagretCv).where(LagretCv.id == lagret_cv_id, LagretCv.konto_id == konto_id)
            )
            return True

    def slett_konto(self, *, konto_id: str) -> bool:
        """Sletter alle kontoens analyser, lagrede CV-er og selve kontoen i én transaksjon,
        eksplisitt per tabell i rekkefølgen fremmednøklene krever (ingen kaskader). `False`
        når kontoen ikke finnes."""
        with self._okt.begin() as okt:
            okt.execute(delete(Analyse).where(Analyse.konto_id == konto_id))
            okt.execute(delete(LagretCv).where(LagretCv.konto_id == konto_id))
            svar = okt.execute(delete(Konto).where(Konto.id == konto_id))
            return svar.rowcount > 0
