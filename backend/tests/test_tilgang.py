"""Story 4.7: tilgangskontroll (FR-24, SM-7, AD-12, AD-13).

To kontoer A og B. A kan verken lese, endre eller slette Bs analyser eller CV-er, selv med
id-en: svaret er byte for byte det samme som for en tilfeldig id som ikke finnes, så
«en annens» og «finnes ikke» ikke kan skilles. Bs rader er urørt etterpå, og ingen liste viser
Bs data. I tillegg en arkitekturtest: hver innholdsfunksjon i lagringsadapteren krever
`konto_id`, og ingen spørring mot `analyse` eller `lagret_cv` mangler filter på den.
"""

from __future__ import annotations

import ast
import inspect
import textwrap
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.adapters.lagring import Lagring
from app.adapters.testsett import Testpar, Testsett
from tests.kontoapp import KontoApp, bygg_kontoapp, feilsvar, konto_id, lagre, lagre_kropp

REPO_FIL = Path(__file__).resolve().parents[1] / "app" / "adapters" / "lagring" / "repo.py"


@pytest.fixture(scope="module")
def par() -> dict[str, Testpar]:
    return {p.id: p for p in Testsett().alle_testpar()}


@pytest.fixture(scope="module")
def app_(tmp_path_factory: pytest.TempPathFactory):
    kontoapp = bygg_kontoapp(tmp_path_factory.mktemp("tilgang"), "tilgang")
    yield kontoapp
    kontoapp.app.state.lagring.lukk()


class ToKontoer:
    """A med én lagret analyse; B med to analyser på hver sin CV."""

    def __init__(self, app: KontoApp, par: dict[str, Testpar]) -> None:
        self.a: TestClient = app.ny_klient()
        self.b: TestClient = app.ny_klient()
        self.a_id, self.b_id = konto_id(self.a), konto_id(self.b)
        self.a_analyse = lagre(self.a, par["01-okonomi"], "As analyse")
        # B har samme CV som A bruker, så en gjenbruk av Bs CV-id ville gått gjennom tekstsjekken.
        self.b_okonomi = lagre(self.b, par["01-okonomi"], "Bs hemmelige analyse om økonomi")
        self.b_it = lagre(self.b, par["02-informatikk"], "Bs hemmelige analyse om IT")
        self.b_analyser = [self.b_okonomi["id"], self.b_it["id"]]
        self.b_cver = [self.b_okonomi["lagret_cv_id"], self.b_it["lagret_cv_id"]]
        self.b_navn = ["Bs hemmelige analyse om økonomi", "Bs hemmelige analyse om IT"]


@pytest.fixture
def to(app_: KontoApp, par: dict[str, Testpar]) -> ToKontoer:
    return ToKontoer(app_, par)


def _likt_som_ukjent(fremmed, ukjent) -> None:
    """Svaret på en annens id er det samme som på en id som ikke finnes, byte for byte."""
    feilsvar(fremmed, 404, "IKKE_FUNNET")
    assert fremmed.status_code == ukjent.status_code
    assert fremmed.content == ukjent.content
    assert fremmed.headers.get("content-type") == ukjent.headers.get("content-type")


# --- Ruter med id -----------------------------------------------------------------------------


def test_a_kan_ikke_lese_bs_analyse_eller_cv(app_, to):
    for_b, for_a = app_.dump(to.b_id), app_.dump(to.a_id)
    for analyse_id in to.b_analyser:
        _likt_som_ukjent(to.a.get(f"/api/analyser/{analyse_id}"), to.a.get(f"/api/analyser/{uuid.uuid4()}"))
    for cv_id in to.b_cver:
        _likt_som_ukjent(to.a.get(f"/api/cver/{cv_id}"), to.a.get(f"/api/cver/{uuid.uuid4()}"))
    assert app_.dump(to.b_id) == for_b
    assert app_.dump(to.a_id) == for_a
    # B ser fortsatt sitt eget.
    assert to.b.get(f"/api/analyser/{to.b_analyser[0]}").status_code == 200
    assert to.b.get(f"/api/cver/{to.b_cver[0]}").status_code == 200


def test_a_kan_ikke_endre_bs_analyse(app_, par, to):
    for_b, for_a = app_.dump(to.b_id), app_.dump(to.a_id)
    for analyse_id in to.b_analyser:
        # En gyldig kropp fra A, så bare eierskapet kan gi feilen.
        kropp = lagre_kropp(to.a, par["01-okonomi"], "Overskrevet av A")
        fremmed = to.a.put(f"/api/analyser/{analyse_id}", json=kropp)
        ukjent = to.a.put(f"/api/analyser/{uuid.uuid4()}", json=kropp)
        _likt_som_ukjent(fremmed, ukjent)
    assert app_.dump(to.b_id) == for_b
    assert app_.dump(to.a_id) == for_a
    assert to.b.get(f"/api/analyser/{to.b_analyser[0]}").json()["navn"] == to.b_navn[0]


def test_a_kan_ikke_slette_bs_analyse_eller_cv(app_, to):
    for_b, for_a = app_.dump(to.b_id), app_.dump(to.a_id)
    for analyse_id in to.b_analyser:
        _likt_som_ukjent(to.a.delete(f"/api/analyser/{analyse_id}"), to.a.delete(f"/api/analyser/{uuid.uuid4()}"))
    for cv_id in to.b_cver:
        _likt_som_ukjent(to.a.delete(f"/api/cver/{cv_id}"), to.a.delete(f"/api/cver/{uuid.uuid4()}"))
    assert app_.dump(to.b_id) == for_b
    assert app_.dump(to.a_id) == for_a
    assert app_.rader(to.b_id) == {"analyse": 2, "lagret_cv": 2, "konto": 1}


# --- Lister ------------------------------------------------------------------------------------


def test_lister_gap_og_mine_data_viser_bare_egne_data(app_, par):
    a = app_.ny_klient()
    forste = lagre(a, par["01-okonomi"], "As første")
    lagre(a, par["01-okonomi"], "As andre", lagret_cv_id=forste["lagret_cv_id"])
    gap_for = a.get("/api/gap").json()
    assert gap_for["gap"], "A trenger tilbakevendende gap for at sammenligningen skal si noe"

    b = app_.ny_klient()
    b_navn = "Bs hemmelige analyse"
    b_lagret = [lagre(b, par[p], b_navn) for p in ("01-okonomi", "02-informatikk", "02-informatikk")]
    b_id = konto_id(b)
    b_ider = {b_id} | {x["id"] for x in b_lagret} | {x["lagret_cv_id"] for x in b_lagret}

    for sti in ("/api/analyser", "/api/cver", "/api/gap", "/api/mine-data", "/api/konto/meg"):
        svar = a.get(sti)
        assert svar.status_code == 200, sti
        assert not any(i in svar.text for i in b_ider), sti
        assert b_navn not in svar.text, sti
    # Bs analyser endrer ikke As tilbakevendende gap.
    assert a.get("/api/gap").json() == gap_for
    data = a.get("/api/mine-data").json()
    a_id = konto_id(a)
    assert len(data["analyser"]) == app_.antall("analyse", a_id) == 2
    assert len(data["cver"]) == app_.antall("lagret_cv", a_id) == 1
    assert data["konto"]["epost"] != b.get("/api/konto/meg").json()["konto"]["epost"]


# --- Lagring med en annens lagret_cv_id ---------------------------------------------------------


def _cv_eier(app_: KontoApp, cv_id: str) -> str | None:
    rader = app_.sql("SELECT konto_id FROM lagret_cv WHERE id = ?", cv_id)
    return rader[0][0] if rader else None


def test_post_med_bs_cv_id_lager_ny_cv_for_a(app_, par, to):
    for_b = app_.dump(to.b_id)
    bs_cv = to.b_okonomi["lagret_cv_id"]
    svar = to.a.post("/api/analyser", json=lagre_kropp(to.a, par["01-okonomi"], "A med Bs CV-id", bs_cv))
    assert svar.status_code == 201
    ny_cv = svar.json()["lagret_cv_id"]
    assert ny_cv != bs_cv
    assert _cv_eier(app_, ny_cv) == to.a_id
    assert _cv_eier(app_, bs_cv) == to.b_id
    ((eier,),) = app_.sql("SELECT konto_id FROM analyse WHERE id = ?", svar.json()["id"])
    assert eier == to.a_id
    assert app_.dump(to.b_id) == for_b
    assert app_.sql("SELECT COUNT(*) FROM analyse WHERE lagret_cv_id = ? AND konto_id != ?", bs_cv, to.b_id) == [(0,)]


def test_put_med_bs_cv_id_lager_ny_cv_for_a(app_, par, to):
    for_b = app_.dump(to.b_id)
    bs_cv = to.b_okonomi["lagret_cv_id"]
    kropp = lagre_kropp(to.a, par["01-okonomi"], "A oppdatert med Bs CV-id", bs_cv)
    svar = to.a.put(f"/api/analyser/{to.a_analyse['id']}", json=kropp)
    assert svar.status_code == 200
    cv_id = svar.json()["lagret_cv_id"]
    assert cv_id != bs_cv
    assert _cv_eier(app_, cv_id) == to.a_id
    ((eier, pekt),) = app_.sql("SELECT konto_id, lagret_cv_id FROM analyse WHERE id = ?", to.a_analyse["id"])
    assert (eier, pekt) == (to.a_id, cv_id)
    assert app_.dump(to.b_id) == for_b


# --- Arkitektur: hver innholdsfunksjon krever konto_id (AD-12) --------------------------------

# Funksjoner på kontonivå som med rette ikke har `konto_id` som nøkkelordargument.
KONTONIVA = {
    "opprett_tabeller",
    "lukk",
    "opprett_konto",
    "finn_konto_med_epost",
    "finn_konto_med_id",
    "antall_kontoer",
}
INNHOLDSMODELLER = {"Analyse", "LagretCv"}


def _offentlige_metoder(klasse: type) -> dict[str, object]:
    return {
        navn: f
        for navn, f in inspect.getmembers(klasse, inspect.isfunction)
        if not navn.startswith("_")
    }


def _mangler_konto_id(klasse: type) -> list[str]:
    """Offentlige metoder utenfor `KONTONIVA` uten et påkrevd `konto_id`-argument."""
    brudd = []
    for navn, f in _offentlige_metoder(klasse).items():
        if navn in KONTONIVA:
            continue
        param = inspect.signature(f).parameters.get("konto_id")
        if param is None or param.default is not inspect.Parameter.empty:
            brudd.append(navn)
    return brudd


def _er_modell(node: ast.AST) -> bool:
    """`Analyse`/`LagretCv`, også kvalifisert (`modeller.Analyse`)."""
    return (isinstance(node, ast.Name) and node.id in INNHOLDSMODELLER) or (
        isinstance(node, ast.Attribute) and node.attr in INNHOLDSMODELLER
    )


def _nevner_modell(node: ast.AST) -> bool:
    return any(_er_modell(n) for n in ast.walk(node))


def _er_konto_kolonne(node: ast.AST) -> bool:
    return isinstance(node, ast.Attribute) and node.attr == "konto_id" and _er_modell(node.value)


def _filtrerer_pa_konto(vilkar: list[ast.AST]) -> bool:
    """Et `<Modell>.konto_id == …` (eller `… == <Modell>.konto_id`) i et `.where`/`.filter`-argument."""
    return any(
        isinstance(n, ast.Compare)
        and len(n.ops) == 1
        and isinstance(n.ops[0], ast.Eq)
        and (_er_konto_kolonne(n.left) or _er_konto_kolonne(n.comparators[0]))
        for v in vilkar
        for n in ast.walk(v)
    )


def _sporringer_uten_konto_id(kilde: str) -> list[str]:
    """`select`/`update`/`delete` mot `Analyse`/`LagretCv` (nevnt i egne argumenter eller i
    `.select_from`/`.join` i kjeden) der ingen `.where`/`.filter` i kjeden har
    `<Modell>.konto_id == …`, og `okt.get(Analyse|LagretCv, id)` (henting på id alene)."""
    tre = ast.parse(textwrap.dedent(kilde))
    forelder: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tre):
        for barn in ast.iter_child_nodes(node):
            forelder[barn] = node
    brudd = []
    for node in ast.walk(tre):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get":
            if node.args and _er_modell(node.args[0]):
                brudd.append(f"linje {node.lineno}: get({ast.unparse(node.args[0])}, …)")
            continue
        if not (isinstance(node.func, ast.Name) and node.func.id in {"select", "update", "delete"}):
            continue
        # Klatre opp gjennom metodekjeden: select(...).select_from(...).where(...).order_by(...)
        kilder: list[ast.AST] = list(node.args)
        vilkar: list[ast.AST] = []
        kjede: ast.AST = node
        while True:
            opp = forelder.get(kjede)
            if isinstance(opp, ast.Attribute) and opp.value is kjede:
                kjede = opp
            elif isinstance(opp, ast.Call) and opp.func is kjede:
                kjede = opp
                metode = opp.func.attr if isinstance(opp.func, ast.Attribute) else ""
                if metode in {"select_from", "join"}:
                    kilder.extend(opp.args)
                elif metode in {"where", "filter"}:
                    vilkar.extend(opp.args)
            else:
                break
        if any(_nevner_modell(k) for k in kilder) and not _filtrerer_pa_konto(vilkar):
            brudd.append(f"linje {node.lineno}: {node.func.id}(…) uten konto_id")
    return brudd


def test_hver_innholdsfunksjon_i_lagringen_krever_konto_id():
    metoder = _offentlige_metoder(Lagring)
    # Allow-listen må stå for funksjoner som finnes, så et nytt navn ikke slipper gjennom.
    assert KONTONIVA <= set(metoder)
    assert _mangler_konto_id(Lagring) == []
    # Ingen innholdsfunksjon kan kalles uten konto_id.
    innhold = set(metoder) - KONTONIVA
    assert {"hent_analyse", "hent_lagret_cv", "slett_analyse", "slett_lagret_cv", "oppdater_analyse"} <= innhold


def test_ingen_sporring_mot_innhold_uten_konto_id():
    assert _sporringer_uten_konto_id(REPO_FIL.read_text(encoding="utf-8")) == []


def test_tilgangstesten_fanger_brudd():
    class Lekk:
        def opprett_tabeller(self) -> None: ...
        def hent_analyse(self, *, analyse_id: str) -> None: ...
        def hent_lagret_cv(self, *, konto_id: str | None = None, lagret_cv_id: str) -> None: ...
        def list_analyser(self, *, konto_id: str) -> None: ...

    assert sorted(_mangler_konto_id(Lekk)) == ["hent_analyse", "hent_lagret_cv"]

    kilde = """
    def hent(okt, analyse_id, konto_id):
        okt.scalars(select(Analyse).where(Analyse.id == analyse_id)).one_or_none()
        okt.get(LagretCv, analyse_id)
        okt.execute(delete(LagretCv).where(LagretCv.id == analyse_id))
        okt.scalar(select(func.count()).select_from(Analyse).where(Analyse.id == analyse_id))
        okt.execute(select(Analyse.konto_id).where(Analyse.id == analyse_id).order_by(Analyse.konto_id))
        okt.execute(select(Analyse).where(Analyse.konto_id != konto_id))
        okt.execute(update(modeller.LagretCv).where(modeller.LagretCv.id == analyse_id).values(sprak="nb"))
        okt.get(modeller.Analyse, analyse_id)
        okt.scalars(select(Analyse).where(Analyse.id == analyse_id, Analyse.konto_id == konto_id))
        okt.execute(select(Analyse.id).where(Analyse.konto_id == konto_id).order_by(Analyse.id))
        okt.scalar(select(func.count()).select_from(LagretCv).where(konto_id == LagretCv.konto_id))
        okt.get(Konto, konto_id)
        okt.scalar(select(func.count()).select_from(Konto))
    """
    brudd = _sporringer_uten_konto_id(kilde)
    linjer = sorted(int(b.split(":")[0].removeprefix("linje ")) for b in brudd)
    # Linje 3–10 i kilden er brudd; 11–15 er lovlige.
    assert linjer == list(range(3, 11)), brudd
    assert any("get(LagretCv" in b for b in brudd)
    assert any("get(modeller.Analyse" in b for b in brudd)
    assert any("update(" in b for b in brudd)
