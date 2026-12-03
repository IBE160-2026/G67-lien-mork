"""Klassifisering av nøkkelord mot CV-en (FR-5, FR-7, AD-5).

Treff, Delvis treff og Ikke funnet avgjøres med egne, deterministiske regler, uten
ekstern NLP og uten språkmodell. Inndata er allerede kanonisert (`tekst.kanoniser`).
"""

import re
from dataclasses import dataclass
from enum import StrEnum

from app.core.synonymer import hent_synonymer


class Klassifisering(StrEnum):
    TREFF = "treff"
    DELVIS_TREFF = "delvis_treff"
    IKKE_FUNNET = "ikke_funnet"


@dataclass(frozen=True)
class Del:
    tekst: str
    uthevet: bool


@dataclass(frozen=True)
class Sitat:
    deler: list[Del]

    @property
    def tekst(self) -> str:
        return "".join(d.tekst for d in self.deler)


@dataclass(frozen=True)
class Klassifisert:
    tekst: str
    klassifisering: Klassifisering
    sitat: Sitat | None
    synonym: str | None


# Tillatte bøyningsendelser (Treff-regelen og samme_nokkelord).
ENDELSER: dict[str, tuple[str, ...]] = {
    "nb": ("e", "en", "et", "er", "ene", "a", "ar", "ane", "n", "r", "ne", "s", "ers", "ens", "ets"),
    "en": ("s", "es"),
}

# Stammen må ha minst så mange tegn før en bøyningsendelse godtas.
MIN_STAMME = 3

# Norske nøkkelord med minst så mange bokstaver kan også være del av et sammensatt ord.
MIN_SAMMENSATT = 5

# Ord er bokstaver/sifre, med `+` og `#` på slutten (C++, C#). Punktum mellom bokstaver
# eller sifre hører til ordet («Node.js», «ASP.NET», «f.eks»); et punktum til slutt gjør
# det ikke («SQL.» gir `sql`).
_ORD = re.compile(r"[^\W_]+(?:\.[^\W_]+)*[+#]*")
# Tillatt mellom ordene i et nøkkelord med flere ord: mellomrom/tab eller én bindestrek,
# eller nøyaktig de skilletegnene nøkkelordet selv har der (f.eks. «/» i «CI/CD»).
_MELLOM_ORD = re.compile(r"[ \t]*-?[ \t]*")
_LISTELINJE = re.compile(r"^\s*(?:[-*•|]|\d{1,2}[.)])\s")
# Listemerket (eller tabellens første `|`) med mellomrommet etter; sitatet starter etter det.
_LISTEMERKE = re.compile(r"\s*(?:[-*•|]|\d{1,2}[.)])\s+")
SETNINGSGRENSE = re.compile(r"[.!?]\s+")
_SETNINGSSLUTT = re.compile(r"[.!?](?=\s|$)")


@dataclass(frozen=True)
class _Ord:
    tekst: str  # casefold
    start: int
    slutt: int


def _ordliste(tekst: str) -> list[_Ord]:
    return [_Ord(m.group().casefold(), m.start(), m.end()) for m in _ORD.finditer(tekst)]


def _tokener(tekst: str) -> list[str]:
    return [o.tekst for o in _ordliste(tekst)]


def har_ord(tekst: str) -> bool:
    """Om teksten har minst ett ord etter samme ordregel som klassifiseringen."""
    return bool(_tokener(tekst))


def _sjekk_sprak(sprak: str) -> None:
    if sprak not in ENDELSER:
        raise ValueError(f"Ukjent språk: {sprak!r}")


def _med_endelse(lang: str, stamme: str, sprak: str) -> bool:
    """Om `lang` er `stamme` pluss én tillatt endelse (stammen har minst MIN_STAMME tegn)."""
    return len(stamme) >= MIN_STAMME and any(lang == stamme + e for e in ENDELSER[sprak])


def _lik_ord(a: str, b: str, sprak: str) -> bool:
    """Symmetrisk: like, eller det ene er det andre pluss én tillatt endelse."""
    return a == b or _med_endelse(a, b, sprak) or _med_endelse(b, a, sprak)


def _ord_treffer(cv_ord: str, ord: str, sprak: str, sammensatt: bool) -> bool:
    if _lik_ord(cv_ord, ord, sprak):
        return True
    if not sammensatt:
        return False
    # Første del av et sammensatt ord, eller siste del (eventuelt med endelse).
    return cv_ord.startswith(ord) or any(cv_ord.endswith(ord + e) for e in ("", *ENDELSER[sprak]))


def _finn_forste(
    uttrykk: str, tekst: str, tekst_ord: list[_Ord], sprak: str
) -> tuple[int, int] | None:
    """Tegnområdet (hele ord) for første forekomst av uttrykket etter Treff-regelen."""
    uttrykk_ord = _ordliste(uttrykk)
    ord = [o.tekst for o in uttrykk_ord]
    if not ord:
        return None
    skille = [uttrykk[a.slutt : b.start] for a, b in zip(uttrykk_ord, uttrykk_ord[1:])]
    sammensatt = (
        sprak == "nb" and len(ord) == 1 and sum(t.isalpha() for t in ord[0]) >= MIN_SAMMENSATT
    )
    n = len(ord)
    for i in range(len(tekst_ord) - n + 1):
        kandidat = tekst_ord[i : i + n]
        if (
            all(kandidat[j].tekst == ord[j] for j in range(n - 1))
            and _ord_treffer(kandidat[-1].tekst, ord[-1], sprak, sammensatt)
            and all(
                _MELLOM_ORD.fullmatch(mellom := tekst[kandidat[j].slutt : kandidat[j + 1].start])
                or mellom == skille[j]
                for j in range(n - 1)
            )
        ):
            return kandidat[0].start, kandidat[-1].slutt
    return None


def _sitat(tekst: str, start: int, slutt: int) -> Sitat:
    """Hele linjen hvis den er en liste- eller tabellinje, ellers setningen i linjen."""
    linje_start = tekst.rfind("\n", 0, start) + 1
    linje_slutt = tekst.find("\n", slutt)
    if linje_slutt == -1:
        linje_slutt = len(tekst)

    if _LISTELINJE.match(tekst[linje_start:linje_slutt]):
        # Hele linjen, men uten listemerket (eller tabellens første «|») og mellomrommet etter.
        merke = _LISTEMERKE.match(tekst, linje_start, linje_slutt)
        fra = min(merke.end() if merke else linje_start, start)
        til = linje_slutt
    else:
        fra = linje_start
        for m in SETNINGSGRENSE.finditer(tekst, linje_start, linje_slutt):
            if m.end() <= start:
                fra = m.end()
            else:
                break
        m = _SETNINGSSLUTT.search(tekst[:linje_slutt], slutt)
        til = m.end() if m else linje_slutt

    # Mellomrom først og sist hører ikke til sitatet.
    while fra < start and tekst[fra].isspace():
        fra += 1
    while til > slutt and tekst[til - 1].isspace():
        til -= 1

    deler = [
        Del(tekst[fra:start], False),
        Del(tekst[start:slutt], True),
        Del(tekst[slutt:til], False),
    ]
    return Sitat(deler=[d for d in deler if d.tekst])


def finn_sitat(uttrykk: str, tekst: str, sprak: str) -> Sitat | None:
    """Sitatet for første forekomst av uttrykket i teksten (Treff-regelen), eller None.

    Brukes for CV-en og for `annonse_sitat` i stillingsannonsen."""
    _sjekk_sprak(sprak)
    omrade = _finn_forste(uttrykk, tekst, _ordliste(tekst), sprak)
    return _sitat(tekst, *omrade) if omrade else None


def uthev(tekst: str, uttrykk: list[str], sprak: str) -> Sitat:
    """Hele teksten som segmenter, med første forekomst av hvert uttrykk uthevet.

    Samme Treff-regel som `finn_sitat`. Overlappende forekomster slås ikke sammen; den som
    starter først (ved lik start den lengste), beholdes. Uten forekomster er hele teksten
    ett segment uten utheving."""
    _sjekk_sprak(sprak)
    tekst_ord = _ordliste(tekst)
    omrader = sorted(
        {o for u in uttrykk if (o := _finn_forste(u, tekst, tekst_ord, sprak)) is not None},
        key=lambda o: (o[0], -o[1]),
    )
    deler: list[Del] = []
    pos = 0
    for start, slutt in omrader:
        if start < pos:
            continue
        deler.append(Del(tekst[pos:start], False))
        deler.append(Del(tekst[start:slutt], True))
        pos = slutt
    deler.append(Del(tekst[pos:], False))
    return Sitat(deler=[d for d in deler if d.tekst])


def _samme_uten_synonymer(a: str, b: str, sprak: str) -> bool:
    ta, tb = _tokener(a), _tokener(b)
    if not ta or not tb or len(ta) != len(tb):
        return False
    return all(_lik_ord(x, y, sprak) for x, y in zip(ta, tb, strict=True))


def _synonymer_for(nokkelord: str, sprak: str) -> list[str]:
    """Synonymene til nøkkelordet, slik de står i listen, i listens rekkefølge."""
    funnet: list[str] = []
    for a, b in hent_synonymer().get(sprak, []):
        if _samme_uten_synonymer(nokkelord, a, sprak):
            funnet.append(b)
        elif _samme_uten_synonymer(nokkelord, b, sprak):
            funnet.append(a)
    return funnet


def synonymer_for(nokkelord: str, sprak: str) -> list[str]:
    """Synonymene til nøkkelordet fra synonymlisten for samme språk, i listens rekkefølge."""
    _sjekk_sprak(sprak)
    return _synonymer_for(nokkelord, sprak)


def samme_nokkelord(a: str, b: str, sprak: str, med_synonymer: bool) -> bool:
    """Om a og b er samme nøkkelord: symmetrisk, uten sammensetningsregelen (AD-5).

    Ord for ord: like (små bokstaver), eller det ene er det andre pluss én tillatt
    endelse. Med synonymer er a og b også like når de danner et par i listen."""
    _sjekk_sprak(sprak)
    if _samme_uten_synonymer(a, b, sprak):
        return True
    if not med_synonymer:
        return False
    return any(
        (_samme_uten_synonymer(a, x, sprak) and _samme_uten_synonymer(b, y, sprak))
        or (_samme_uten_synonymer(a, y, sprak) and _samme_uten_synonymer(b, x, sprak))
        for x, y in hent_synonymer().get(sprak, [])
    )


def fjern_duplikater(nokkelord: list[str], sprak: str) -> list[str]:
    """Beholder første forekomst og fjerner senere nøkkelord som er samme nøkkelord."""
    _sjekk_sprak(sprak)
    resultat: list[str] = []
    for kandidat in nokkelord:
        if not any(samme_nokkelord(kandidat, tidligere, sprak, False) for tidligere in resultat):
            resultat.append(kandidat)
    return resultat


def klassifiser(nokkelord: str, cv: str, sprak: str) -> Klassifisert:
    """Treff, Delvis treff (via synonymlisten for samme språk) eller Ikke funnet."""
    _sjekk_sprak(sprak)
    cv_ord = _ordliste(cv)
    omrade = _finn_forste(nokkelord, cv, cv_ord, sprak)
    if omrade:
        return Klassifisert(nokkelord, Klassifisering.TREFF, _sitat(cv, *omrade), None)
    if _tokener(nokkelord):
        for synonym in _synonymer_for(nokkelord, sprak):
            omrade = _finn_forste(synonym, cv, cv_ord, sprak)
            if omrade:
                return Klassifisert(
                    nokkelord, Klassifisering.DELVIS_TREFF, _sitat(cv, *omrade), synonym
                )
    return Klassifisert(nokkelord, Klassifisering.IKKE_FUNNET, None, None)


def klassifiser_alle(nokkelord_liste: list[str], cv: str, sprak: str) -> list[Klassifisert]:
    """Klassifiserer hvert nøkkelord i rekkefølge; indeksen i listen er nøkkelordets identitet."""
    _sjekk_sprak(sprak)
    return [klassifiser(n, cv, sprak) for n in nokkelord_liste]
