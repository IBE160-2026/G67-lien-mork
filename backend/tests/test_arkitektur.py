"""Arkitekturtester for importretningen (AD-3, AD-6, AD-12) og miljøvariabler (AD-7)."""

import ast
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app"

# Moduler kjernen aldri kan importere: andre lag, I/O-biblioteker, filsystem, nettverk og klokke.
FORBUDT_I_CORE = {
    "app.api",
    "app.services",
    "app.adapters",
    "app.config",
    "app.main",
    "app.logg",
    "anthropic",
    "sqlalchemy",
    "httpx",
    "pypdf",
    "requests",
    "urllib",
    "http",
    "socket",
    "sqlite3",
    "os",
    "pathlib",
    "io",
    "shutil",
    "tempfile",
    "glob",
    "fileinput",
    "subprocess",
    "time",
    "datetime",
}


def _modulnavn(fil: Path, rot: Path) -> str:
    deler = fil.relative_to(rot.parent).with_suffix("").parts
    if deler[-1] == "__init__":
        deler = deler[:-1]
    return ".".join(deler)


def _importer(fil: Path, rot: Path = APP) -> set[str]:
    """Alle importerte moduler i fila, med relative importer løst opp til absolutte navn."""
    tre = ast.parse(fil.read_text(encoding="utf-8"), filename=str(fil))
    pakke = _modulnavn(fil, rot)
    if fil.name != "__init__.py":
        pakke = pakke.rsplit(".", 1)[0]
    navn: set[str] = set()
    for node in ast.walk(tre):
        if isinstance(node, ast.Import):
            navn.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pakke.split(".")
                base = base[: len(base) - (node.level - 1)]
                modul = ".".join(base + ([node.module] if node.module else []))
            else:
                modul = node.module or ""
            navn.add(modul)
            navn.update(f"{modul}.{alias.name}" for alias in node.names)
    return navn


def _treffer(modul: str, forbudt: str) -> bool:
    return modul == forbudt or modul.startswith(forbudt + ".")


def _forbudte_kall(fil: Path) -> bool:
    tre = ast.parse(fil.read_text(encoding="utf-8"))
    return any(
        isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name)
        and n.func.id in {"open", "__import__", "exec", "eval"}
        for n in ast.walk(tre)
    )


def _brudd_i_core(rot: Path) -> list[str]:
    brudd = []
    for fil in sorted((rot / "core").rglob("*.py")):
        for modul in _importer(fil, rot):
            if any(_treffer(modul, f) for f in FORBUDT_I_CORE):
                brudd.append(f"{fil.relative_to(rot)}: {modul}")
        if _forbudte_kall(fil):
            brudd.append(f"{fil.relative_to(rot)}: open/exec/eval/__import__")
    return brudd


def test_core_importerer_ingen_forbudte_moduler():
    assert _brudd_i_core(APP) == []


def test_api_importerer_ikke_adaptere():
    brudd = [
        f"{fil.relative_to(APP)}: {modul}"
        for fil in sorted((APP / "api").rglob("*.py"))
        for modul in _importer(fil)
        if _treffer(modul, "app.adapters")
    ]
    assert brudd == []


def test_anthropic_bare_i_sprakmodelladapteren():
    """AD-6: bare `adapters/sprakmodell/anthropic_klient.py` importerer `anthropic`."""
    tillatt = APP / "adapters" / "sprakmodell" / "anthropic_klient.py"
    brudd = [
        str(fil.relative_to(APP))
        for fil in APP.rglob("*.py")
        if fil != tillatt and any(_treffer(m, "anthropic") for m in _importer(fil))
    ]
    assert brudd == []
    assert "anthropic" in _importer(tillatt)


def test_pypdf_bare_i_pdf_adapteren():
    """AD-22: bare `adapters/pdf.py` importerer `pypdf` (også i skript og tester)."""
    tillatt = APP / "adapters" / "pdf.py"
    filer = [*APP.rglob("*.py"), *(APP.parent / "scripts").rglob("*.py")]
    filer += (APP.parent / "tests").rglob("*.py")
    brudd = [
        str(fil.relative_to(APP.parent))
        for fil in filer
        if fil != tillatt and any(_treffer(m, "pypdf") for m in _importer(fil, APP))
    ]
    assert brudd == []
    assert "pypdf" in _importer(tillatt)


def test_sqlalchemy_bare_i_lagringsadapteren():
    """AD-12: bare `adapters/lagring/` importerer `sqlalchemy` (også i skript og tester)."""
    tillatt = APP / "adapters" / "lagring"
    filer = [*APP.rglob("*.py"), *(APP.parent / "scripts").rglob("*.py")]
    filer += (APP.parent / "tests").rglob("*.py")
    brudd = [
        str(fil.relative_to(APP.parent))
        for fil in filer
        if tillatt not in fil.parents and any(_treffer(m, "sqlalchemy") for m in _importer(fil, APP))
    ]
    assert brudd == []
    i_adapteren = set().union(*(_importer(fil) for fil in tillatt.rglob("*.py")))
    assert any(_treffer(m, "sqlalchemy") for m in i_adapteren)


def test_bare_config_leser_miljovariabler():
    brudd = []
    for fil in APP.rglob("*.py"):
        if fil == APP / "config.py":
            continue
        tre = ast.parse(fil.read_text(encoding="utf-8"))
        for node in ast.walk(tre):
            if isinstance(node, ast.Attribute) and node.attr in {"environ", "getenv", "putenv"}:
                brudd.append(str(fil.relative_to(APP)))
            if isinstance(node, ast.ImportFrom) and node.module == "os":
                if any(a.name in {"environ", "getenv"} for a in node.names):
                    brudd.append(str(fil.relative_to(APP)))
    assert brudd == []


def test_arkitekturtesten_fanger_brudd(tmp_path: Path):
    rot = tmp_path / "app"
    (rot / "core").mkdir(parents=True)
    (rot / "core" / "x.py").write_text(
        "import os\nfrom ..adapters import noe\nfrom . import feilkoder\nopen('f')\n",
        encoding="utf-8",
    )
    brudd = _brudd_i_core(rot)
    assert any(b.endswith(": os") for b in brudd)
    assert any("app.adapters" in b for b in brudd)
    assert any("open" in b for b in brudd)
    assert not any("feilkoder" in b for b in brudd)


def test_hashlib_bare_i_fingeravtrykk():
    tillatt = APP / "core" / "fingeravtrykk.py"
    brudd = [
        str(fil.relative_to(APP))
        for fil in APP.rglob("*.py")
        if fil != tillatt and any(_treffer(m, "hashlib") for m in _importer(fil))
    ]
    assert brudd == []


def test_lingua_er_tillatt_i_core():
    assert not any(_treffer("lingua", f) for f in FORBUDT_I_CORE)
    assert "lingua" in _importer(APP / "core" / "sprak.py")


# Bygges uten å stå som én streng, slik at denne fila ikke selv treffer søket.
_TESTDATA = "".join(["test", "data"])
REPO = APP.parents[1]
TILLATT_TESTDATA = {
    REPO / "backend" / "app" / "adapters" / "testsett.py",
    # Dokumentasjonstesten for synonymlisten (AD-23) sammenligner med .md-fila direkte.
    REPO / "backend" / "tests" / "test_synonymer.py",
}


def _strenger_uten_docstringer(fil: Path) -> list[str]:
    tre = ast.parse(fil.read_text(encoding="utf-8"))
    docstringer: set[int] = set()
    for node in ast.walk(tre):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.body and isinstance(node.body[0], ast.Expr):
                docstringer.add(id(node.body[0].value))
    return [
        n.value
        for n in ast.walk(tre)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstringer
    ]


def test_bare_testsettet_leser_testdata():
    """AD-8: bare `adapters/testsett.py` (og synonymdokumentasjonstesten) viser til testdata."""
    filer = list((REPO / "backend" / "app").rglob("*.py"))
    filer += list((REPO / "backend" / "tests").rglob("*.py"))
    filer += list((REPO / "backend" / "scripts").rglob("*.py"))
    brudd = [
        str(fil.relative_to(REPO))
        for fil in filer
        if fil not in TILLATT_TESTDATA
        and any(_TESTDATA in s.lower() for s in _strenger_uten_docstringer(fil))
    ]
    assert brudd == []


def test_frontend_leser_ikke_testdata():
    frontend = REPO / "frontend"
    brudd = [
        str(fil.relative_to(REPO))
        for mappe in ("app", "components", "lib")
        if (frontend / mappe).is_dir()
        for fil in (frontend / mappe).rglob("*")
        if fil.suffix in {".ts", ".tsx", ".js", ".jsx", ".mjs"}
        and _TESTDATA in fil.read_text(encoding="utf-8").lower()
    ]
    assert brudd == []


def test_testdata_sjekken_fanger_brudd(tmp_path: Path):
    fil = tmp_path / "x.py"
    docstring = f'"""Nevner .docs/{_TESTDATA} i docstring."""\n'
    fil.write_text(docstring + f'STI = ".docs/{_TESTDATA}"\n', encoding="utf-8")
    assert any(_TESTDATA in s for s in _strenger_uten_docstringer(fil))
    fil.write_text(docstring, encoding="utf-8")
    assert not any(_TESTDATA in s for s in _strenger_uten_docstringer(fil))


def test_bare_avhengigheten_leser_okt_cookien():
    """AD-13: ingen rute leser cookien selv; bare `api/avhengigheter.py` gjør det."""
    tillatt = APP / "api" / "avhengigheter.py"
    brudd = []
    for fil in APP.rglob("*.py"):
        if fil == tillatt:
            continue
        tre = ast.parse(fil.read_text(encoding="utf-8"))
        for node in ast.walk(tre):
            if isinstance(node, ast.Attribute) and node.attr == "cookies":
                brudd.append(str(fil.relative_to(APP)))
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("fastapi"):
                if any(a.name in {"Cookie", "APIKeyCookie"} for a in node.names):
                    brudd.append(str(fil.relative_to(APP)))
    assert brudd == []
    assert "cookies" in tillatt.read_text(encoding="utf-8")
