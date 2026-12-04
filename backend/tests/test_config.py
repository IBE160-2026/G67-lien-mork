from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from app.config import (
    BACKEND_DIR,
    ENV_FIL,
    MODELL,
    OppstartFeil,
    les_innstillinger,
)


def test_env_fil_ligger_i_repo_roten():
    assert ENV_FIL.name == ".env"
    assert ENV_FIL.parent == BACKEND_DIR.parent


def test_mangler_demo_mode_gir_demomodus(tom_env_fil):
    innstillinger = les_innstillinger(miljo={}, env_fil=tom_env_fil)
    assert innstillinger.demomodus is True
    assert innstillinger.modell == MODELL == "claude-haiku-5-5"


def test_tom_demo_mode_gir_demomodus(tom_env_fil):
    assert les_innstillinger(miljo={"DEMO_MODE": "  "}, env_fil=tom_env_fil).demomodus


def test_demomodus_lager_nokler_i_minnet(tom_env_fil):
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=tom_env_fil)
    Fernet(innstillinger.encryption_key.encode())  # gyldig nøkkel
    assert len(innstillinger.jwt_secret) >= 32
    assert innstillinger.anthropic_api_key is None
    assert innstillinger.database_fil == BACKEND_DIR / "demo.db"


def test_demomodus_lager_nye_nokler_hver_gang(tom_env_fil):
    a = les_innstillinger(miljo={}, env_fil=tom_env_fil)
    b = les_innstillinger(miljo={}, env_fil=tom_env_fil)
    assert a.jwt_secret != b.jwt_secret


def test_normal_modus_uten_nokler_feiler_og_navngir_variablene(tom_env_fil):
    with pytest.raises(OppstartFeil) as feil:
        les_innstillinger(
            miljo={"DEMO_MODE": "false", "ANTHROPIC_API_KEY": "", "JWT_SECRET": ""},
            env_fil=tom_env_fil,
        )
    melding = str(feil.value)
    for navn in ("ANTHROPIC_API_KEY", "ENCRYPTION_KEY", "JWT_SECRET"):
        assert navn in melding


def test_normal_modus_med_ugyldige_nokler_viser_aldri_verdiene(tom_env_fil):
    hemmelig_fernet = "ikke-en-fernet-nokkel-HEMMELIG"
    hemmelig_jwt = "kort-HEMMELIG"
    with pytest.raises(OppstartFeil) as feil:
        les_innstillinger(
            miljo={
                "DEMO_MODE": "false",
                "ANTHROPIC_API_KEY": "sk-HEMMELIG-NOKKEL",
                "ENCRYPTION_KEY": hemmelig_fernet,
                "JWT_SECRET": hemmelig_jwt,
            },
            env_fil=tom_env_fil,
        )
    melding = str(feil.value)
    assert "ENCRYPTION_KEY" in melding
    assert "JWT_SECRET" in melding
    assert "ANTHROPIC_API_KEY" not in melding
    assert "HEMMELIG" not in melding


def test_normal_modus_med_gyldige_nokler(gyldig_miljo, tom_env_fil):
    innstillinger = les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil)
    assert innstillinger.demomodus is False
    assert innstillinger.encryption_key == gyldig_miljo["ENCRYPTION_KEY"]
    assert innstillinger.jwt_secret == gyldig_miljo["JWT_SECRET"]
    assert innstillinger.database_fil == BACKEND_DIR / "app.db"


def test_ugyldig_demo_mode_feiler(tom_env_fil):
    with pytest.raises(OppstartFeil) as feil:
        les_innstillinger(miljo={"DEMO_MODE": "kanskje"}, env_fil=tom_env_fil)
    assert "DEMO_MODE" in str(feil.value)
    assert "kanskje" not in str(feil.value)


def test_env_fil_leses_og_prosessmiljo_gar_foran(tmp_path: Path, gyldig_miljo):
    env = tmp_path / ".env"
    linjer = [f"{k}={v}" for k, v in gyldig_miljo.items()]
    env.write_text("# kommentar\n\n" + "\n".join(linjer) + "\n", encoding="utf-8")

    fra_fil = les_innstillinger(miljo={}, env_fil=env)
    assert fra_fil.demomodus is False
    assert fra_fil.anthropic_api_key == gyldig_miljo["ANTHROPIC_API_KEY"]

    overstyrt = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=env)
    assert overstyrt.demomodus is True


def test_tom_verdi_i_prosessmiljo_faller_tilbake_til_fil(tmp_path: Path):
    env = tmp_path / ".env"
    env.write_text('DEMO_MODE="false"\nANTHROPIC_API_KEY=\n', encoding="utf-8")
    with pytest.raises(OppstartFeil) as feil:
        les_innstillinger(miljo={"DEMO_MODE": ""}, env_fil=env)
    assert "ANTHROPIC_API_KEY" in str(feil.value)


def test_env_fil_med_bom_leses(tmp_path: Path):
    env = tmp_path / ".env"
    env.write_text("DEMO_MODE=false\n", encoding="utf-8-sig")
    with pytest.raises(OppstartFeil) as feil:
        les_innstillinger(miljo={}, env_fil=env)
    assert "ANTHROPIC_API_KEY" in str(feil.value)


def test_env_fil_med_export_leses(tmp_path: Path):
    env = tmp_path / ".env"
    env.write_text("export DEMO_MODE=false\n", encoding="utf-8")
    with pytest.raises(OppstartFeil) as feil:
        les_innstillinger(miljo={}, env_fil=env)
    assert "ANTHROPIC_API_KEY" in str(feil.value)


def test_repr_viser_ikke_hemmeligheter(gyldig_miljo, tom_env_fil):
    tekst = repr(les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil))
    assert gyldig_miljo["ENCRYPTION_KEY"] not in tekst
    assert gyldig_miljo["JWT_SECRET"] not in tekst
    assert gyldig_miljo["ANTHROPIC_API_KEY"] not in tekst


def test_data_dir_flytter_databasefila(tmp_path: Path, gyldig_miljo, tom_env_fil):
    # Docker-oppsettet setter DATA_DIR, så databasen kan ligge i et volum.
    demo = les_innstillinger(miljo={"DATA_DIR": str(tmp_path)}, env_fil=tom_env_fil)
    assert demo.database_fil == tmp_path / "demo.db"
    normal = les_innstillinger(miljo={**gyldig_miljo, "DATA_DIR": str(tmp_path)}, env_fil=tom_env_fil)
    assert normal.database_fil == tmp_path / "app.db"


def test_tom_data_dir_gir_backend_mappen(tom_env_fil):
    innstillinger = les_innstillinger(miljo={"DATA_DIR": "  "}, env_fil=tom_env_fil)
    assert innstillinger.database_fil == BACKEND_DIR / "demo.db"
