from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.config import Innstillinger, les_innstillinger
from app.main import lag_app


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
