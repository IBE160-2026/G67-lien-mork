"""AD-16: den innsjekkede `frontend/lib/openapi.json` stemmer med Pydantic-modellene."""

import json
from pathlib import Path

from scripts.eksporter_openapi import main, openapi_json

REPO = Path(__file__).resolve().parents[2]
INNSJEKKET = REPO / "frontend" / "lib" / "openapi.json"


def test_innsjekket_openapi_er_oppdatert():
    """Feiler når `skjema.py` er endret uten at `npm run typer` er kjørt."""
    innsjekket = json.loads(INNSJEKKET.read_text(encoding="utf-8"))
    assert json.loads(openapi_json()) == innsjekket


def test_skriver_fila_og_ingen_midlertidig_fil(tmp_path: Path):
    mal = tmp_path / "openapi.json"
    mal.write_text("gammelt", encoding="utf-8")
    assert main([str(mal)]) == 0
    assert json.loads(mal.read_text(encoding="utf-8")) == json.loads(openapi_json())
    assert b"\r\n" not in mal.read_bytes()
    assert [p.name for p in tmp_path.iterdir()] == ["openapi.json"]


def test_uten_argument_gir_feilkode(tmp_path: Path):
    assert main([]) == 2
