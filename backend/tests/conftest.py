from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app import main
from app.adapters.lagring import Lagring, apne_lagring
from app.config import Innstillinger, les_innstillinger
from app.main import lag_app

# Den ekte byggeren, før `lagring_i_minnet` bytter den ut (brukes av tester av databasefila).
BYGG_LAGRING_PA_FIL = main._bygg_lagring


@pytest.fixture(autouse=True)
def lagring_i_minnet(monkeypatch: pytest.MonkeyPatch) -> None:
    """Alle apper i testene bruker SQLite i minnet, aldri `demo.db` eller `app.db` i backend/."""

    def i_minnet(innstillinger: Innstillinger) -> Lagring:
        return apne_lagring(None, innstillinger.encryption_key, ny_fil=False)

    monkeypatch.setattr(main, "_bygg_lagring", i_minnet)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "demokonto: appen i demomodus lager demokontoen (ellers hoppes seedingen over)"
    )


@pytest.fixture(autouse=True)
def uten_demokonto(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """`lag_app` i demomodus lager ikke demokontoen i testene, så de fleste testene slipper
    bcrypt og seks analyser per app. Tester som trenger kontoen, merkes `demokonto`."""
    if request.node.get_closest_marker("demokonto") is None:
        monkeypatch.setattr(main, "seed_demokonto", lambda **_: "")


@pytest.fixture
def tom_env_fil(tmp_path: Path) -> Path:
    """En .env-sti som ikke finnes, slik at testene aldri leser den ekte .env."""
    return tmp_path / "finnes-ikke.env"


@pytest.fixture
def demo_innstillinger(tom_env_fil: Path) -> Innstillinger:
    return les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=tom_env_fil)


@pytest.fixture
def gyldig_miljo() -> dict[str, str]:
    return {
        "DEMO_MODE": "false",
        "ANTHROPIC_API_KEY": "sk-test-ikke-ekte",
        "ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
        "JWT_SECRET": "x" * 40,
    }


@pytest.fixture
def klient(demo_innstillinger: Innstillinger) -> TestClient:
    return TestClient(lag_app(demo_innstillinger), raise_server_exceptions=False)
