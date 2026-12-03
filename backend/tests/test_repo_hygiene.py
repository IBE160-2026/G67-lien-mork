"""Hemmeligheter og databaser holdes utenfor Git, og `.env.example` har tomme hemmeligheter (AD-14)."""

import shutil
import subprocess
from pathlib import PurePosixPath

import pytest

from app.config import BACKEND_DIR, _les_env_fil

REPO_ROT = BACKEND_DIR.parent
HEMMELIGHETER = ("ANTHROPIC_API_KEY", "ENCRYPTION_KEY", "JWT_SECRET")


def test_env_eksempel_har_demomodus_og_tomme_hemmeligheter():
    # Samme parser som appen bruker for .env.
    verdier = _les_env_fil(REPO_ROT / ".env.example")
    assert verdier.get("DEMO_MODE") == "true"
    for navn in HEMMELIGHETER:
        assert navn in verdier, f"{navn} mangler i .env.example"
        assert verdier[navn] == "", f"{navn} skal være tom i .env.example"


def _sporede_filer() -> list[str]:
    if shutil.which("git") is None:
        pytest.skip("git er ikke tilgjengelig")
    try:
        resultat = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=REPO_ROT,
            capture_output=True,
            check=True,
            timeout=30,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
        pytest.skip("git ls-files virket ikke (ikke et Git-repo?)")
    tekst = resultat.stdout.decode("utf-8", errors="surrogateescape")
    return [sti for sti in tekst.split("\0") if sti]


def _er_ulovlig(sti: str) -> bool:
    navn = PurePosixPath(sti).name.lower()
    if navn == ".env" or (navn.startswith(".env.") and not navn.endswith(".example")):
        return True
    return navn.endswith(".db") or ".db-" in navn


@pytest.mark.parametrize(
    ("sti", "ulovlig"),
    [
        (".env", True),
        ("backend/.env", True),
        (".env.local", True),
        (".env.example", False),
        (".env.prod.example", False),
        ("backend/demo.db", True),
        ("backend/app.db-journal", True),
        ("app.db-wal", True),
        ("README.md", False),
        ("frontend/env.ts", False),
    ],
)
def test_monstrene_for_ulovlige_filer(sti: str, ulovlig: bool):
    assert _er_ulovlig(sti) is ulovlig


def test_ingen_env_eller_database_er_sporet_i_git():
    filer = _sporede_filer()
    assert filer, "git ls-files ga ingen filer"
    assert [sti for sti in filer if _er_ulovlig(sti)] == []
