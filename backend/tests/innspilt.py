"""Felles sjekker for analyser av testparene med de ekte, ferdiginnspilte svarene (story 2.2).

Svarene er spilt inn fra Claude, så testene binder seg ikke til fasitens nøkkelordtabell
eller en bestemt score. De sjekker i stedet at analysen henger sammen med det innspilte
svaret, og at gapene i fasiten blir funnet (SM-1).
"""

from __future__ import annotations

from typing import Any

from app.adapters.sprakmodell.anthropic_klient import MAKS_ORD_PER_NOKKELORD
from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.port import MAKS_NOKKELORD
from app.adapters.testsett import Testpar, Testsett
from app.core.klassifisering import samme_nokkelord
from app.core.score import regn_score
from app.services.analyse import MIN_NOKKELORD


def innspilte_nokkelord(testsett: Testsett, par: Testpar) -> list[str]:
    return DemoKlient(testsett).hent_nokkelord(par.annonse).nokkelord


def sjekk_analyse(data: dict[str, Any], testsett: Testsett, par: Testpar) -> None:
    """`data` er analysesvaret som JSON fra ruten, eller `asdict` av servicens `Analyse`."""
    nokkelord = data["nokkelord"]
    tekster = [n["tekst"] for n in nokkelord]
    assert tekster == innspilte_nokkelord(testsett, par)
    assert MIN_NOKKELORD <= len(nokkelord) <= MAKS_NOKKELORD
    assert data["merknader"] == []
    assert [n["indeks"] for n in nokkelord] == list(range(len(nokkelord)))
    assert all(1 <= len(t.split()) <= MAKS_ORD_PER_NOKKELORD for t in tekster)

    klassifiseringer = [n["klassifisering"] for n in nokkelord]
    score = regn_score(klassifiseringer)
    assert data["score"] == score.score
    assert data["fordeling"] == {
        "treff": score.fordeling.treff,
        "delvis_treff": score.fordeling.delvis_treff,
        "ikke_funnet": score.fordeling.ikke_funnet,
    }
    assert data["gap"] == [i for i, k in enumerate(klassifiseringer) if k == "ikke_funnet"]

    for n in nokkelord:
        if n["klassifisering"] == "ikke_funnet":
            assert (n["sitat"], n["synonym"]) == (None, None)
        else:
            assert n["sitat"] is not None
        if n["klassifisering"] == "delvis_treff":
            assert n["synonym"]

    # SM-1: minst 4 av 5 gap i fasiten er blant gapene.
    fasit = testsett.les_fasit(par.id)
    gap = [tekster[i] for i in data["gap"]]
    funnet = [
        g
        for g in fasit.gap
        if any(samme_nokkelord(g, x, par.sprak, med_synonymer=True) for x in gap)
    ]
    assert len(funnet) >= len(fasit.gap) - 1, f"{par.id}: fant {funnet} av {fasit.gap}"
