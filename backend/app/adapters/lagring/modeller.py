"""Tabellene i databasen (AD-12). Opprettes med `create_all` ved oppstart.

`KONTO` (story 4.1), `LAGRET_CV` og `ANALYSE` (story 4.3). E-post, passordhash og
samtykketidspunkt er de eneste persondataene som lagres ukryptert. Alle innholdsfelter
(kolonnene som slutter på `_kryptert`) er Fernet-tokener fra `kryptering.py`; ukryptert
står bare id-er, `konto_id`, `lagret_cv_id`, tidsstempler og `sprak`.

Endres modellene, må `app.db` slettes (ingen migrering i v1, AD-12).
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Konto(Base):
    __tablename__ = "konto"

    # UUID4 som streng.
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    # Alltid med små bokstaver, så samme adresse ikke kan registreres to ganger.
    epost: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    # bcrypt-hash; passordet selv lagres aldri.
    passord_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    # ISO 8601 i UTC.
    samtykke_tid: Mapped[str] = mapped_column(String(40), nullable=False)
    opprettet: Mapped[str] = mapped_column(String(40), nullable=False)


class LagretCv(Base):
    __tablename__ = "lagret_cv"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    konto_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("konto.id"), nullable=False, index=True
    )
    cv_kryptert: Mapped[str] = mapped_column(Text, nullable=False)
    sprak: Mapped[str] = mapped_column(String(2), nullable=False)
    opprettet: Mapped[str] = mapped_column(String(40), nullable=False)


class Analyse(Base):
    __tablename__ = "analyse"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    konto_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("konto.id"), nullable=False, index=True
    )
    # Hver analyse peker på nøyaktig én lagret CV (AD-19).
    lagret_cv_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("lagret_cv.id"), nullable=False, index=True
    )
    navn_kryptert: Mapped[str] = mapped_column(Text, nullable=False)
    annonse_kryptert: Mapped[str] = mapped_column(Text, nullable=False)
    score_kryptert: Mapped[str] = mapped_column(Text, nullable=False)
    # JSON av tjenerens eget `AnalyseResultat` (øyeblikksbildet, AD-19).
    resultat_kryptert: Mapped[str] = mapped_column(Text, nullable=False)
    # JSON av trinn 2-svaret (formen til `ForbedreSvar`), eller NULL uten trinn 2.
    trinn2_kryptert: Mapped[str | None] = mapped_column(Text, nullable=True)
    sprak: Mapped[str] = mapped_column(String(2), nullable=False)
    opprettet: Mapped[str] = mapped_column(String(40), nullable=False)
    endret: Mapped[str] = mapped_column(String(40), nullable=False)
