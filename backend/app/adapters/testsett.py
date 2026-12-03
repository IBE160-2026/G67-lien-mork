"""Testsettet (AD-8): eneste kode som leser `.docs/testdata/`.

Hvert testpar ligger i en egen mappe med `testpar.json` (`{id, fagfelt, stillingstittel,
sprak}`), `cv.md`, `stillingsannonse.md` og `fasit.md`. Fra Markdown-filene leses bare selve
teksten: overskriftsmerker (`# `, `## ` …) og `**` fjernes, listestreker beholdes, og
resultatet går gjennom `kanoniser`. Fasiten leses bare av testene og gis aldri til API-et.

Ferdiginnspilte svar ligger i `ferdiginnspilt/<PROMPT_VERSJON>/<fingeravtrykk>.json`.
Kanttilfellene (PRD §7) ligger i `kanttilfeller/<navn>/<fil>.md` og leses med `les_kanttilfelle`;
PDF-ene der leses som bytes med `les_kanttilfelle_pdf`.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from app.core.klassifisering import Klassifisering
from app.core.tekst import kanoniser

# backend/app/adapters/testsett.py -> repo-roten er tre nivåer over `app`.
TESTDATA = Path(__file__).resolve().parents[3] / ".docs" / "testdata"
FERDIGINNSPILT = "ferdiginnspilt"
KANTTILFELLER = "kanttilfeller"

_OVERSKRIFT = re.compile(r"^[ \t]*#{1,6}[ \t]+", re.MULTILINE)
_FINGERAVTRYKK = re.compile(r"[0-9a-f]{64}")
_PROMPT_VERSJON = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]*")
_TESTPAR_ID = re.compile(r"[0-9a-z-]+")
_KANTTILFELLE_FIL = re.compile(r"[0-9a-z-]+\.md")
_KANTTILFELLE_PDF = re.compile(r"[0-9a-z-]+\.pdf")
_FORVENTET = {
    "treff": Klassifisering.TREFF,
    "delvis treff": Klassifisering.DELVIS_TREFF,
    "gap": Klassifisering.IKKE_FUNNET,
    "ikke funnet": Klassifisering.IKKE_FUNNET,
}


@dataclass(frozen=True)
class Testpar:
    __test__ = False  # ikke en pytest-klasse

    id: str
    fagfelt: str
    stillingstittel: str
    sprak: str
    cv: str
    annonse: str


@dataclass(frozen=True)
class Fasit:
    gap: list[str]
    forventet: list[tuple[str, Klassifisering]]


def fjern_markdown(tekst: str) -> str:
    """Lett Markdown-stripping: overskriftsmerker og `**` fjernes, deretter `kanoniser`."""
    tekst = kanoniser(tekst)
    tekst = _OVERSKRIFT.sub("", tekst)
    tekst = tekst.replace("**", "")
    return kanoniser(tekst)


def _seksjon(linjer: list[str], start: str) -> list[str]:
    """Linjene under `## <start>…` fram til neste `## `-overskrift."""
    ut: list[str] = []
    inne = False
    for linje in linjer:
        if linje.startswith("## "):
            if inne:
                break
            inne = linje[3:].strip().startswith(start)
            continue
        if inne:
            ut.append(linje)
    return ut


def _les_fasit_tekst(tekst: str) -> Fasit:
    linjer = kanoniser(tekst).split("\n")

    forventet: list[tuple[str, Klassifisering]] = []
    for linje in _seksjon(linjer, "Forventede nøkkelord"):
        if not linje.startswith("|"):
            continue
        celler = [c.strip() for c in linje.strip().strip("|").split("|")]
        if len(celler) < 3 or not celler[0].isdigit():
            continue  # overskriftsrad og skillelinje
        verdi = celler[2].replace("*", "").strip().lower()
        if verdi not in _FORVENTET:
            raise ValueError(f"Ukjent forventet klassifisering i fasit: {celler[2]!r}")
        forventet.append((celler[1], _FORVENTET[verdi]))

    gap: list[str] = []
    for linje in _seksjon(linjer, "Forventede gap"):
        treff = re.match(r"^\d+\.\s+(.+)$", linje.strip())
        if treff:
            gap.append(treff.group(1).strip())

    if not forventet or not gap:
        raise ValueError("Fasiten mangler nøkkelordtabell eller gapliste")
    return Fasit(gap=gap, forventet=forventet)


class Testsett:
    """Leser testparene, fasitene og de ferdiginnspilte svarene fra `rot`."""

    __test__ = False  # ikke en pytest-klasse

    def __init__(self, rot: Path = TESTDATA) -> None:
        self.rot = rot

    def _testpar_mappe(self, testpar_id: str) -> Path:
        if not _TESTPAR_ID.fullmatch(testpar_id):
            raise KeyError(testpar_id)
        mappe = self.rot / testpar_id
        if not (mappe / "testpar.json").is_file():
            raise KeyError(testpar_id)
        return mappe

    @staticmethod
    def _les(sti: Path) -> str:
        return sti.read_text(encoding="utf-8")

    def _les_testpar(self, mappe: Path) -> Testpar:
        meta = json.loads(self._les(mappe / "testpar.json"))
        if meta.get("id") != mappe.name:
            raise ValueError(f"testpar.json i {mappe.name} har feil id")
        if meta.get("sprak") not in {"nb", "en"}:
            raise ValueError(f"testpar.json i {mappe.name} har ugyldig sprak")
        return Testpar(
            id=meta["id"],
            fagfelt=meta["fagfelt"],
            stillingstittel=meta["stillingstittel"],
            sprak=meta["sprak"],
            cv=fjern_markdown(self._les(mappe / "cv.md")),
            annonse=fjern_markdown(self._les(mappe / "stillingsannonse.md")),
        )

    @cached_property
    def _testpar(self) -> tuple[Testpar, ...]:
        mapper = sorted(
            (m for m in self.rot.iterdir() if (m / "testpar.json").is_file()),
            key=lambda m: m.name,
        )
        return tuple(self._les_testpar(m) for m in mapper)

    def alle_testpar(self) -> list[Testpar]:
        """Alle testparene, sortert på id. Leses fra disk første gang og huskes."""
        return list(self._testpar)

    def les_fasit(self, testpar_id: str) -> Fasit:
        """Fasiten for et testpar. Bare for tester; gis aldri til API-et."""
        return _les_fasit_tekst(self._les(self._testpar_mappe(testpar_id) / "fasit.md"))

    def les_kanttilfelle(self, navn: str, fil: str) -> str:
        """Teksten i `kanttilfeller/<navn>/<fil>` (en Markdown-fil), lest som testparene.

        Ukjent eller ugyldig navn eller fil gir `KeyError`."""
        if not _TESTPAR_ID.fullmatch(navn) or not _KANTTILFELLE_FIL.fullmatch(fil):
            raise KeyError(f"{navn}/{fil}")
        sti = self.rot / KANTTILFELLER / navn / fil
        if not sti.is_file():
            raise KeyError(f"{navn}/{fil}")
        return fjern_markdown(self._les(sti))

    def les_kanttilfelle_pdf(self, navn: str, fil: str) -> bytes:
        """Bytene i `kanttilfeller/<navn>/<fil>` (en PDF), uendret.

        Ukjent eller ugyldig navn eller fil gir `KeyError`."""
        if not _TESTPAR_ID.fullmatch(navn) or not _KANTTILFELLE_PDF.fullmatch(fil):
            raise KeyError(f"{navn}/{fil}")
        sti = self.rot / KANTTILFELLER / navn / fil
        if not sti.is_file():
            raise KeyError(f"{navn}/{fil}")
        return sti.read_bytes()

    def _svarfil(self, prompt_versjon: str, fingeravtrykk: str) -> Path:
        if not _PROMPT_VERSJON.fullmatch(prompt_versjon) or ".." in prompt_versjon:
            raise ValueError("Ugyldig promptversjon")
        if not _FINGERAVTRYKK.fullmatch(fingeravtrykk):
            raise ValueError("Ugyldig fingeravtrykk")
        return self.rot / FERDIGINNSPILT / prompt_versjon / f"{fingeravtrykk}.json"

    def innspilte_versjoner(self) -> list[str]:
        """Promptversjonene som har en mappe med ferdiginnspilte svar, sortert."""
        mappe = self.rot / FERDIGINNSPILT
        if not mappe.is_dir():
            return []
        return sorted(m.name for m in mappe.iterdir() if m.is_dir())

    def les_ferdiginnspilt(self, prompt_versjon: str, fingeravtrykk: str) -> dict[str, Any] | None:
        """Det ferdiginnspilte svaret for fingeravtrykket, eller `None` om det ikke finnes."""
        sti = self._svarfil(prompt_versjon, fingeravtrykk)
        if not sti.is_file():
            return None
        data = json.loads(self._les(sti))
        if not isinstance(data, dict):
            raise ValueError("Ferdiginnspilt svar er ikke et JSON-objekt")
        return data

    def skriv_ferdiginnspilt(
        self, prompt_versjon: str, fingeravtrykk: str, data: dict[str, Any]
    ) -> Path:
        """Skriver et svar som UTF-8-JSON (`ensure_ascii=False`, LF) og returnerer stien."""
        sti = self._svarfil(prompt_versjon, fingeravtrykk)
        sti.parent.mkdir(parents=True, exist_ok=True)
        innhold = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        sti.write_text(innhold, encoding="utf-8", newline="\n")
        return sti
