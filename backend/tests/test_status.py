import pytest
from fastapi.testclient import TestClient

from app import main
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.config import OppstartFeil, les_innstillinger
from app.main import lag_app


def test_status_i_demomodus(klient: TestClient):
    svar = klient.get("/api/status")
    assert svar.status_code == 200
    assert svar.json() == {
        "demomodus": True,
        "prompt_versjon": PROMPT_VERSJON,
        "modell": "claude-haiku-5-5",
    }


def test_status_i_normal_modus(gyldig_miljo, tom_env_fil):
    innstillinger = les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil)
    svar = TestClient(lag_app(innstillinger)).get("/api/status")
    assert svar.status_code == 200
    assert svar.json()["demomodus"] is False


def test_oppstartfeil_gir_melding_og_exit_kode(monkeypatch, capsys):
    def feiler(*_args, **_kwargs):
        raise OppstartFeil("Seksti-sju kan ikke starte: ANTHROPIC_API_KEY mangler")

    monkeypatch.setattr(main, "les_innstillinger", feiler)
    with pytest.raises(SystemExit) as avslutt:
        main.bygg_app_eller_avslutt()
    assert avslutt.value.code == 1
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_normal_modus_uten_nokler_stopper_prosessen(monkeypatch, capsys, tom_env_fil):
    ekte = main.les_innstillinger

    def uten_nokler(*_args, **_kwargs):
        return ekte(miljo={"DEMO_MODE": "false"}, env_fil=tom_env_fil)

    monkeypatch.setattr(main, "les_innstillinger", uten_nokler)
    with pytest.raises(SystemExit) as avslutt:
        main.bygg_app_eller_avslutt()
    assert avslutt.value.code != 0
    feilutskrift = capsys.readouterr().err
    for navn in ("ANTHROPIC_API_KEY", "ENCRYPTION_KEY", "JWT_SECRET"):
        assert navn in feilutskrift
