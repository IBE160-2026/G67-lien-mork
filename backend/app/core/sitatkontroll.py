"""Sitatkontrollen (AD-11, FR-12–FR-15, §6.1, SM-2): ingen dikting fra språkmodellen.

Rene regler uten I/O: hvert sitat skal stå ordrett i den kanoniske CV-en (bare forskjeller
i mellomrom og linjeskift godtas), og tekst som nevner et nøkkelord som er Ikke funnet,
finnes med samme Treff-regel som klassifiseringen (`klassifisering.finn_sitat`).
"""

import re

from app.core.klassifisering import SETNINGSGRENSE, finn_sitat, har_ord, synonymer_for

# Et sitat kan ikke gå over en blank linje eller inn i et nytt listepunkt/en ny tabellrad.
# Søkes bare innenfor sitatets område i CV-en, så `$` er slutten av sitatet.
_NY_BLOKK = re.compile(r"\n[ \t]*(?:\n|(?:[-*•|]|\d{1,2}[.)])(?:\s|$))")
_ORDTEGN = re.compile(r"\w")


def normaliser_mellomrom(tekst: str) -> str:
    """Alt mellomrom (også linjeskift og tab) blir ett mellomrom; ingenting først og sist."""
    return " ".join(tekst.split())


def _normaliser_med_posisjoner(tekst: str) -> tuple[str, list[int]]:
    """Som `normaliser_mellomrom`, pluss posisjonen i `tekst` for hvert tegn i resultatet."""
    tegn: list[str] = []
    posisjoner: list[int] = []
    for i, t in enumerate(tekst):
        if t.isspace():
            if tegn and tegn[-1] != " ":
                tegn.append(" ")
                posisjoner.append(i)
        else:
            tegn.append(t)
            posisjoner.append(i)
    if tegn and tegn[-1] == " ":
        tegn.pop()
        posisjoner.pop()
    return "".join(tegn), posisjoner


def _er_ordtegn(tegn: str) -> bool:
    return bool(_ORDTEGN.fullmatch(tegn))


def sitat_i_cv(sitat: str, cv: str) -> bool:
    """Om sitatet står ordrett i CV-en (store/små bokstaver teller, mellomrom normaliseres).

    Sitatet må ha minst ett ord og starte og slutte på ordgrenser i CV-en («xcel» eller «e»
    består ikke). Det kan gå over linjeskift inne i en setning, men ikke over en blank linje
    eller inn i et nytt listepunkt eller en ny tabellrad. Et tomt sitat består aldri."""
    normalisert = normaliser_mellomrom(sitat)
    if not normalisert or not har_ord(normalisert):
        return False
    cv_norm, posisjoner = _normaliser_med_posisjoner(cv)
    start = cv_norm.find(normalisert)
    while start != -1:
        slutt = start + len(normalisert)
        ordgrense_start = not (
            start > 0 and _er_ordtegn(normalisert[0]) and _er_ordtegn(cv_norm[start - 1])
        )
        ordgrense_slutt = not (
            slutt < len(cv_norm) and _er_ordtegn(normalisert[-1]) and _er_ordtegn(cv_norm[slutt])
        )
        if (
            ordgrense_start
            and ordgrense_slutt
            and not _NY_BLOKK.search(cv, posisjoner[start], posisjoner[slutt - 1] + 1)
        ):
            return True
        start = cv_norm.find(normalisert, start + 1)
    return False


def nevnte_ikke_funnet(tekst: str, ikke_funnet: list[str], sprak: str) -> list[str]:
    """Nøkkelordene som er Ikke funnet og som teksten nevner etter Treff-regelen.

    Teksten nevner også nøkkelordet når den nevner et synonym for det (synonymlisten for
    samme språk); da returneres nøkkelordet. I samme rekkefølge som `ikke_funnet`."""
    return [
        n
        for n in ikke_funnet
        if any(finn_sitat(f, tekst, sprak) is not None for f in [n, *synonymer_for(n, sprak)])
    ]


def dele_setninger(tekst: str) -> list[str]:
    """Deler et avsnitt i setninger.

    Samme setningsgrense som sitatene i klassifiseringen: `.`, `!` eller `?` fulgt av
    mellomrom. Et linjeskift avslutter også en setning. Tomme biter fjernes."""
    setninger: list[str] = []
    for linje in tekst.splitlines():
        pos = 0
        for m in SETNINGSGRENSE.finditer(linje):
            setninger.append(linje[pos : m.start() + 1])
            pos = m.end()
        setninger.append(linje[pos:])
    return [s for s in (normaliser_mellomrom(s) for s in setninger) if s]
