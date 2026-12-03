"""SM-1: gapanalysen på testsettet gjennom `POST /api/analyse`.

For hvert testpar skal minst 4 av 5 gap i fasiten bli funnet (SM-1), og høyst ett gap skal
være falskt (SM-C1): et nøkkelord som er Ikke funnet, men som fasiten sier skal gi Treff eller
Delvis treff. Alt sammenlignes med `samme_nokkelord(..., med_synonymer=True)` (PRD §7).

Nøkkelordene kommer fra de ekte, ferdiginnspilte svarene (story 2.2). Gap som ikke står i
fasiten i det hele tatt (andre krav Claude fant i annonsen), er ikke falske etter SM-C1; de
vurderes manuelt i `ferdiginnspilt/<PROMPT_VERSJON>/KONTROLL.md`.
"""

import pytest
from fastapi.testclient import TestClient

from app.adapters.testsett import Testsett
from app.core.klassifisering import Klassifisering, samme_nokkelord

TESTSETT = Testsett()
IDER = [p.id for p in TESTSETT.alle_testpar()]


def test_alle_fem_testparene_er_med():
    assert IDER == ["01-okonomi", "02-informatikk", "03-sykepleie", "04-ingenior", "05-laerer"]


@pytest.mark.parametrize("testpar_id", IDER)
def test_gapanalysen_treffer_fasiten(klient: TestClient, testpar_id: str):
    par = next(p for p in TESTSETT.alle_testpar() if p.id == testpar_id)
    fasit = TESTSETT.les_fasit(testpar_id)

    svar = klient.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse})
    assert svar.status_code == 200, svar.json()
    data = svar.json()
    assert data["sprak"] == par.sprak
    gap = [data["nokkelord"][i]["tekst"] for i in data["gap"]]

    def samme(a: str, b: str) -> bool:
        return samme_nokkelord(a, b, par.sprak, med_synonymer=True)

    funnet = [g for g in fasit.gap if any(samme(g, x) for x in gap)]
    skal_finnes = [n for n, k in fasit.forventet if k is not Klassifisering.IKKE_FUNNET]
    falske = [x for x in gap if any(samme(x, n) for n in skal_finnes)]
    assert len(funnet) >= len(fasit.gap) - 1, f"{testpar_id}: fant {funnet} av {fasit.gap}"
    assert len(falske) <= 1, f"{testpar_id}: falske gap {falske}"


@pytest.mark.parametrize("testpar_id", IDER)
def test_nokkelordene_star_i_annonsen(klient: TestClient, testpar_id: str):
    """FR-4: nøkkelordene hentes fra annonsen, på annonsens språk, så hvert av dem har et
    annonseutdrag. Et oversatt nøkkelord gir et gap som sammenligningen med fasiten ikke
    ser som falskt, selv om CV-en har kravet (SM-C1)."""
    par = next(p for p in TESTSETT.alle_testpar() if p.id == testpar_id)
    data = klient.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse}).json()
    uten_utdrag = [n["tekst"] for n in data["nokkelord"] if n["annonse_sitat"] is None]
    assert uten_utdrag == [], f"{testpar_id}: står ikke i annonsen: {uten_utdrag}"
