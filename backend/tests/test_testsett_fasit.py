"""SM-1: gapanalysen på testsettet gjennom `POST /api/analyse`.

For hvert testpar skal minst 4 av 5 gap i fasiten bli funnet, og høyst ett gap skal
være falskt. Gapene sammenlignes med `samme_nokkelord(..., med_synonymer=True)` (§7).
"""

import pytest
from fastapi.testclient import TestClient

from app.adapters.testsett import Testsett
from app.core.klassifisering import samme_nokkelord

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
    falske = [x for x in gap if not any(samme(x, g) for g in fasit.gap)]
    assert len(funnet) >= len(fasit.gap) - 1, f"{testpar_id}: fant {funnet} av {fasit.gap}"
    assert len(falske) <= 1, f"{testpar_id}: falske gap {falske}"
