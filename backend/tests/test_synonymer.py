"""Synonymlisten (AD-23): produktdataene stemmer med dokumentasjonen.

Dette er en dokumentasjonstest og leser derfor `.docs/testdata/synonymliste.md` direkte.
"""

from pathlib import Path

from app.core.synonymer import hent_synonymer

DOK = Path(__file__).resolve().parents[2] / ".docs" / "testdata" / "synonymliste.md"
SEKSJONER = {"Norsk": "nb", "Engelsk": "en"}


def _par_fra_dokumentasjonen() -> dict[str, list[tuple[str, str]]]:
    par: dict[str, list[tuple[str, str]]] = {}
    sprak = None
    for linje in DOK.read_text(encoding="utf-8").splitlines():
        if linje.startswith("## "):
            sprak = SEKSJONER.get(linje[3:].strip())
            continue
        if sprak is None or not linje.startswith("|"):
            continue
        celler = [c.strip() for c in linje.strip().strip("|").split("|")]
        if celler[0] == "Uttrykk A" or set(celler[0]) <= {"-", ":"}:
            continue
        par.setdefault(sprak, []).append((celler[0], celler[1]))
    return par


def test_synonymer_stemmer_med_dokumentasjonen():
    dok = _par_fra_dokumentasjonen()
    assert set(dok) == {"nb", "en"}
    assert hent_synonymer() == dok


def test_synonymer_er_bufret():
    assert hent_synonymer() is hent_synonymer()
