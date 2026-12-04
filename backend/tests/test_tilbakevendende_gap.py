"""Story 4.5: tilbakevendende gap (FR-21, AD-5, AD-19).

`GET /api/gap` regnes ut ved lesing fra de lagrede øyeblikksbildene. Reglene testes på
`finn_tilbakevendende_gap` med håndlagde øyeblikksbilder; servicen med den ekte
lagringsadapteren (kryptert, i minnet); ruten gjennom hele appen i demomodus.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.lagring import apne_lagring
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, les_innstillinger
from app.main import lag_app
from app.services.historikk import (
    AnalyseInnhold,
    HistorikkService,
    TilbakevendendeGap,
    finn_tilbakevendende_gap,
)

PASSORD = "hemmelig-passord-42"
KONTO_A = "konto-a"
KONTO_B = "konto-b"


def _resultat(ikke_funnet: list[str], treff: list[str] = ()) -> str:
    """Et minimalt øyeblikksbilde: nøkkelordene med klassifisering (resten trengs ikke)."""
    nokkelord = [
        {"indeks": i, "tekst": t, "klassifisering": k}
        for i, (t, k) in enumerate(
            [(t, "treff") for t in treff] + [(t, "ikke_funnet") for t in ikke_funnet]
        )
    ]
    gap = [n["indeks"] for n in nokkelord if n["klassifisering"] == "ikke_funnet"]
    return json.dumps({"nokkelord": nokkelord, "gap": gap})


@dataclass(frozen=True)
class Rad:
    id: str
    sprak: str
    resultat: str


def _rader(*analyser: tuple[str, list[str]] | tuple[str, list[str], list[str]]) -> list[Rad]:
    """Rader nyeste først, med id-er a0, a1, …"""
    return [Rad(f"a{i}", a[0], _resultat(*a[1:])) for i, a in enumerate(analyser)]


# --- Reglene ---------------------------------------------------------------------------------


def test_sql_og_sql_med_sma_bokstaver_er_samme_gap():
    gap = finn_tilbakevendende_gap(_rader(("nb", ["SQL"]), ("nb", ["sql"]), ("nb", ["Excel"])))
    assert gap == [TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=3)]


def test_teksten_er_formen_fra_den_nyeste_analysen():
    gap = finn_tilbakevendende_gap(_rader(("nb", ["sql"]), ("nb", ["SQL"]), ("nb", ["Sql"])))
    assert gap == [TilbakevendendeGap(tekst="sql", sprak="nb", antall=3, av=3)]


def test_boyningsendelser_er_samme_gap_men_synonymer_er_det_ikke():
    gap = finn_tilbakevendende_gap(
        _rader(
            ("nb", ["budsjetter", "Microsoft Excel"]),
            ("nb", ["budsjetteren", "Excel"]),
        )
    )
    assert gap == [TilbakevendendeGap(tekst="budsjetter", sprak="nb", antall=2, av=2)]


def test_ulike_sprak_sammenlignes_aldri():
    gap = finn_tilbakevendende_gap(
        _rader(("nb", ["SQL"]), ("en", ["SQL"]), ("en", ["sql"]), ("nb", ["Python"]))
    )
    # «SQL» på norsk finnes bare i én norsk analyse; den engelske gruppen har sin egen «av».
    assert gap == [TilbakevendendeGap(tekst="SQL", sprak="en", antall=2, av=2)]


def test_samme_sprak_i_begge_grupper_gir_to_rader():
    gap = finn_tilbakevendende_gap(
        _rader(("nb", ["SQL"]), ("en", ["SQL"]), ("en", ["sql"]), ("nb", ["SQL"]), ("nb", []))
    )
    assert gap == [
        TilbakevendendeGap(tekst="SQL", sprak="en", antall=2, av=2),
        TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=3),
    ]


def test_et_nokkelord_telles_en_gang_per_analyse():
    gap = finn_tilbakevendende_gap(_rader(("nb", ["SQL", "sql", "SQL"]), ("nb", ["Excel"])))
    assert gap == []
    gap = finn_tilbakevendende_gap(_rader(("nb", ["SQL", "sql"]), ("nb", ["SQL"])))
    assert gap == [TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=2)]


def test_bare_ikke_funnet_telles():
    gap = finn_tilbakevendende_gap(_rader(("nb", [], ["SQL"]), ("nb", ["SQL"]), ("nb", [], ["SQL"])))
    assert gap == []


def test_storst_forst_deretter_tekst():
    gap = finn_tilbakevendende_gap(
        _rader(
            ("nb", ["Power BI", "budsjettering", "SQL"]),
            ("nb", ["Power BI", "budsjettering", "SQL", "Arkiv"]),
            ("nb", ["SQL", "Arkiv"]),
            ("nb", []),
            ("nb", []),
        )
    )
    assert [(g.tekst, g.antall, g.av) for g in gap] == [
        ("SQL", 3, 5),
        ("Arkiv", 2, 5),
        ("budsjettering", 2, 5),
        ("Power BI", 2, 5),
    ]


def test_faerre_enn_to_analyser_gir_ingen_gap():
    assert finn_tilbakevendende_gap([]) == []
    assert finn_tilbakevendende_gap(_rader(("nb", ["SQL", "Excel"]))) == []


def test_et_nokkelord_som_binder_to_grupper_slaar_dem_sammen():
    # «budsjetter» og «budsjettet» er ikke samme nøkkelord, men begge er samme som «budsjett».
    gap = finn_tilbakevendende_gap(
        _rader(("nb", ["budsjetter"]), ("nb", ["budsjettet"]), ("nb", ["budsjett"]))
    )
    assert gap == [TilbakevendendeGap(tekst="budsjetter", sprak="nb", antall=3, av=3)]


def test_sammenslaatt_gruppe_teller_hver_analyse_en_gang_uansett_rekkefolge():
    rader = _rader(
        ("nb", ["budsjetter", "budsjettet"]),
        ("nb", ["budsjett"]),
        ("nb", ["budsjettet"]),
    )
    assert finn_tilbakevendende_gap(rader) == [
        TilbakevendendeGap(tekst="budsjetter", sprak="nb", antall=3, av=3)
    ]
    # Den binde-formen først: samme resultat, med teksten fra den nyeste analysen.
    rader = _rader(("nb", ["budsjett"]), ("nb", ["budsjetter"]), ("nb", ["budsjettet"]))
    assert finn_tilbakevendende_gap(rader) == [
        TilbakevendendeGap(tekst="budsjett", sprak="nb", antall=3, av=3)
    ]


def test_c_sharp_c_pluss_pluss_og_c_er_ulike_gap():
    gap = finn_tilbakevendende_gap(_rader(("en", ["C#", "C++", "C"]), ("en", ["c#", "C++", "c"])))
    assert gap == [
        TilbakevendendeGap(tekst="C", sprak="en", antall=2, av=2),
        TilbakevendendeGap(tekst="C#", sprak="en", antall=2, av=2),
        TilbakevendendeGap(tekst="C++", sprak="en", antall=2, av=2),
    ]


def test_nokkelord_uten_ord_sammenlignes_paa_teksten():
    gap = finn_tilbakevendende_gap(_rader(("nb", ["---", "SQL"]), ("nb", ["---"]), ("nb", ["***"])))
    assert gap == [TilbakevendendeGap(tekst="---", sprak="nb", antall=2, av=3)]


@pytest.mark.parametrize("odelagt", ["ikke json", "[1, 2]", '{"nokkelord": 3}'])
def test_odelagt_oyeblikksbilde_hoppes_over_og_logges_med_id(odelagt, caplog):
    rader = [*_rader(("nb", ["SQL"]), ("nb", ["SQL"])), Rad("odelagt-1", "nb", odelagt)]
    with caplog.at_level(logging.WARNING):
        gap = finn_tilbakevendende_gap(rader)
    assert gap == [TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=2)]
    meldinger = [r.getMessage() for r in caplog.records if r.name.startswith("seksti_sju")]
    assert any("odelagt-1" in m for m in meldinger)
    assert not any(odelagt in m for m in meldinger)


def test_ukjent_sprak_hoppes_over_og_logges_med_id(caplog):
    rader = [*_rader(("nb", ["SQL"]), ("nb", ["SQL"])), Rad("tysk-1", "de", _resultat(["SQL"])), Rad("tysk-2", "de", _resultat(["SQL"]))]
    with caplog.at_level(logging.WARNING):
        gap = finn_tilbakevendende_gap(rader)
    assert gap == [TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=2)]
    meldinger = [r.getMessage() for r in caplog.records if r.name.startswith("seksti_sju")]
    assert any("tysk-1" in m for m in meldinger) and any("tysk-2" in m for m in meldinger)


def test_nokkelord_uten_tekst_hoppes_over_men_resten_av_analysen_telles():
    uten_tekst = json.dumps(
        {
            "nokkelord": [
                {"indeks": 0, "klassifisering": "ikke_funnet"},
                {"indeks": 1, "tekst": 7, "klassifisering": "ikke_funnet"},
                "rart",
                {"indeks": 2, "tekst": "SQL", "klassifisering": "ikke_funnet"},
            ]
        }
    )
    rader = [Rad("uten-tekst", "nb", uten_tekst), *_rader(("nb", ["sql"]))]
    assert finn_tilbakevendende_gap(rader) == [TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=2)]


# --- Servicen med lagringsadapteren ----------------------------------------------------------


class _IngenAnalyse:
    """Lesing av gap trenger aldri analysen; et kall her er en feil."""

    def __getattr__(self, navn: str):
        raise AssertionError(f"analysen ble brukt: {navn}")


@pytest.fixture
def lager(demo_innstillinger: Innstillinger):
    lagring = apne_lagring(None, demo_innstillinger.encryption_key, ny_fil=False)
    for konto_id in (KONTO_A, KONTO_B):
        lagring.opprett_konto(
            konto_id=konto_id,
            epost=f"{konto_id}@eksempel.no",
            passord_hash="x",
            samtykke_tid="2026-12-03T00:00:00+00:00",
            opprettet="2026-12-03T00:00:00+00:00",
        )
    yield lagring
    lagring.lukk()


def _lagre_bilde(lager, konto_id: str, minutt: int, sprak: str, ikke_funnet: list[str]) -> str:
    innhold = AnalyseInnhold(
        navn=f"Analyse {minutt}",
        cv="CV-tekst",
        annonse="Annonsetekst",
        score=50,
        resultat=_resultat(ikke_funnet),
        trinn2=None,
        sprak=sprak,
    )
    analyse_id, _ = lager.opprett_analyse(
        konto_id=konto_id, innhold=innhold, foreslatt_cv_id=None, tid=f"2026-12-03T12:{minutt:02d}:00+00:00"
    )
    return analyse_id


def test_tre_lagrede_analyser_der_sql_mangler_i_to(lager):
    """Akseptkriteriet: «SQL» Ikke funnet i to av tre, den ene stavet «sql»."""
    service = HistorikkService(_IngenAnalyse(), lager)  # type: ignore[arg-type]
    _lagre_bilde(lager, KONTO_A, 1, "nb", ["sql", "Excel"])
    _lagre_bilde(lager, KONTO_A, 2, "nb", ["Power BI"])
    _lagre_bilde(lager, KONTO_A, 3, "nb", ["SQL"])
    # En annen kontos analyser telles aldri med.
    _lagre_bilde(lager, KONTO_B, 4, "nb", ["Excel", "Power BI"])

    assert service.tilbakevendende_gap(konto_id=KONTO_A) == [
        TilbakevendendeGap(tekst="SQL", sprak="nb", antall=2, av=3)
    ]
    assert service.tilbakevendende_gap(konto_id=KONTO_B) == []


def test_adapteren_gir_resultatene_nyeste_forst(lager):
    eldst = _lagre_bilde(lager, KONTO_A, 1, "nb", ["sql"])
    nyest = _lagre_bilde(lager, KONTO_A, 2, "en", ["SQL"])
    rader = lager.list_analyseresultater(konto_id=KONTO_A)
    assert [(r.id, r.sprak) for r in rader] == [(nyest, "en"), (eldst, "nb")]
    assert json.loads(rader[1].resultat)["nokkelord"][0]["tekst"] == "sql"
    assert lager.list_analyseresultater(konto_id=KONTO_B) == []


# --- Ruten gjennom appen ---------------------------------------------------------------------


class Ruter:
    def __init__(self, fil: Path, innstillinger: Innstillinger) -> None:
        self.fil = fil
        self.app = lag_app(innstillinger, lagring=apne_lagring(fil, innstillinger.encryption_key, ny_fil=True))
        self._teller = 0

    def ny_klient(self, innlogget: bool = True) -> TestClient:
        klient = TestClient(self.app, raise_server_exceptions=False)
        if innlogget:
            self._teller += 1
            epost = f"gap{self._teller}@eksempel.no"
            assert klient.post("/api/konto", json={"epost": epost, "passord": PASSORD, "samtykke": True}).status_code == 201
            assert klient.post("/api/konto/logg-inn", json={"epost": epost, "passord": PASSORD}).status_code == 200
        return klient


@pytest.fixture(scope="module")
def ruter(tmp_path_factory: pytest.TempPathFactory):
    mappe = tmp_path_factory.mktemp("tilbakevendende-gap")
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=mappe / "finnes-ikke.env")
    ruter = Ruter(mappe / "demo.db", innstillinger)
    yield ruter
    ruter.app.state.lagring.lukk()


@pytest.fixture(scope="module")
def par() -> dict[str, Testpar]:
    return {p.id: p for p in Testsett().alle_testpar()}


def _lagre(klient: TestClient, p: Testpar, navn: str) -> tuple[dict, dict]:
    analyse = klient.post("/api/analyse", json={"cv": p.cv, "annonse": p.annonse}).json()
    svar = klient.post(
        "/api/analyser",
        json={
            "navn": navn,
            "cv": p.cv,
            "annonse": p.annonse,
            "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
            "nokkelord_token": analyse["nokkelord_token"],
        },
    )
    assert svar.status_code == 201
    return svar.json(), analyse


def test_uten_innlogging_gir_ikke_innlogget(ruter):
    svar = ruter.ny_klient(innlogget=False).get("/api/gap")
    assert svar.status_code == 401
    assert svar.json() == {"feil": [{"kode": "IKKE_INNLOGGET", "felt": None, "detaljer": None}]}
    assert svar.headers["cache-control"] == "no-store"


def test_gap_gjennom_appen(ruter, par):
    klient = ruter.ny_klient()
    assert klient.get("/api/gap").json() == {"gap": []}

    _, okonomi = _lagre(klient, par["01-okonomi"], "Første")
    _lagre(klient, par["03-sykepleie"], "Sykepleie")
    _lagre(klient, par["02-informatikk"], "Engelsk")
    # Én analyse av hvert: ingenting går igjen.
    assert klient.get("/api/gap").json() == {"gap": []}

    _lagre(klient, par["01-okonomi"], "Andre")
    svar = klient.get("/api/gap")
    assert svar.status_code == 200
    assert svar.headers["cache-control"] == "no-store"
    gap = svar.json()["gap"]
    ikke_funnet = [n["tekst"] for n in okonomi["nokkelord"] if n["klassifisering"] == "ikke_funnet"]
    # Hvert gap i økonomi-analysen går igjen i 2 av de 3 norske analysene; den engelske telles ikke.
    assert gap == sorted(
        ({"tekst": t, "sprak": "nb", "antall": 2, "av": 3} for t in ikke_funnet),
        key=lambda g: (g["tekst"].casefold(), g["tekst"]),
    )
    assert any(g["tekst"] == "SQL" for g in gap)

    # En annen konto ser ingenting av dette.
    assert ruter.ny_klient().get("/api/gap").json() == {"gap": []}


def test_rad_som_ikke_kan_dekrypteres_telles_ikke_og_logges_med_id(ruter, par, caplog):
    klient = ruter.ny_klient()
    _lagre(klient, par["01-okonomi"], "En")
    _lagre(klient, par["01-okonomi"], "To")
    odelagt, _ = _lagre(klient, par["01-okonomi"], "Tre")
    with closing(sqlite3.connect(ruter.fil)) as db, db:
        db.execute("UPDATE analyse SET resultat_kryptert = ? WHERE id = ?", ("ikke-et-token", odelagt["id"]))

    with caplog.at_level(logging.WARNING):
        svar = klient.get("/api/gap")
    assert svar.status_code == 200
    assert {(g["antall"], g["av"]) for g in svar.json()["gap"]} == {(2, 2)}
    meldinger = [r.getMessage() for r in caplog.records if r.name.startswith("seksti_sju")]
    assert any(odelagt["id"] in m for m in meldinger)
    assert not any("ikke-et-token" in m or "SQL" in m for m in meldinger)
