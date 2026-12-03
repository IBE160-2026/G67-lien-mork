"""Tabellene i databasen (AD-12). Opprettes med `create_all` ved oppstart.

Story 4.1 har bare `KONTO`. E-post, passordhash og samtykketidspunkt er de eneste
persondataene som lagres ukryptert; alle innholdsfelter i senere tabeller krypteres
med `kryptering.py` før de skrives.
"""

from __future__ import annotations

from sqlalchemy import String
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
