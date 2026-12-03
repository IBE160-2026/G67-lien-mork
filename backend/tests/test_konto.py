"""Story 4.1: konto med samtykke (FR-17, AD-12, AD-13, AD-14)."""

import logging
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import bcrypt
import pytest
from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient

from app.adapters.lagring import Kryptering, apne_lagring
from app.config import Innstillinger, OppstartFeil
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services.konto import KontoService
from tests.conftest import BYGG_LAGRING_PA_FIL

EPOST = "Ingrid.Hansen@Eksempel.no"
PASSORD = "hemmelig-passord-42"
FAST_TID = datetime(2026, 12, 3, 9, 30, tzinfo=UTC)
JWT = "j" * 40


@pytest.fixture
def lagring():
    return apne_lagring(None, Fernet.generate_key().decode("ascii"), ny_fil=False)


@pytest.fixture
def service(lagring) -> KontoService:
    # Få bcrypt-runder holder testene raske; hashen er like gyldig.
    return KontoService(lagring, JWT, klokke=lambda: FAST_TID, bcrypt_runder=4)


def _feil(funksjon) -> AppFeil:
    with pytest.raises(AppFeil) as info:
        funksjon()
    return info.value


# --- Service --------------------------------------------------------------------------------


def test_registrer_lagrer_bcrypt_hash_og_samtykketid(service, lagring):
    konto = service.registrer(EPOST, PASSORD, True)

    assert konto.epost == "ingrid.hansen@eksempel.no"
    rad = lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    assert rad is not None
    assert rad.id == konto.id
    assert len(rad.id) == 36 and rad.id[14] == "4"  # UUID4 som streng
    assert rad.passord_hash.startswith("$2b$")
    assert PASSORD not in rad.passord_hash
    assert bcrypt.checkpw(PASSORD.encode("utf-8"), rad.passord_hash.encode("ascii"))
    assert rad.samtykke_tid == "2026-12-03T09:30:00+00:00"
    assert rad.opprettet == rad.samtykke_tid


def test_samtykketiden_er_utc_selv_om_klokken_har_annen_sone(lagring):
    oslo = datetime(2026, 12, 3, 10, 30, tzinfo=timezone(timedelta(hours=1)))
    KontoService(lagring, JWT, klokke=lambda: oslo, bcrypt_runder=4).registrer(EPOST, PASSORD, True)
    rad = lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    assert rad.samtykke_tid == "2026-12-03T09:30:00+00:00"


@pytest.mark.parametrize("samtykke", [False, None, "true", 1, "ja"])
def test_uten_samtykke_true_avvises(service, lagring, samtykke):
    feil = _feil(lambda: service.registrer(EPOST, PASSORD, samtykke))
    assert feil.kode is Feilkode.SAMTYKKE_MANGLER
    assert feil.felt is None
    assert lagring.antall_kontoer() == 0


def test_samtykke_sjekkes_for_alt_annet(service):
    assert _feil(lambda: service.registrer("", "", False)).kode is Feilkode.SAMTYKKE_MANGLER


@pytest.mark.parametrize(
    "epost",
    ["", "   ", "ingrid", "ingrid@", "@eksempel.no", "ingrid@eksempel", "in grid@eksempel.no",
     "ingrid@@eksempel.no", "ingrid@eksempel..no", "a@b." , "x" * 250 + "@e.no"],
)
def test_ugyldig_epost(service, epost):
    feil = _feil(lambda: service.registrer(epost, PASSORD, True))
    assert (feil.kode, feil.felt) == (Feilkode.UGYLDIG_FORESPORSEL, "epost")
    assert feil.detaljer == {"grunn": "ugyldig"}


def test_epost_med_mellomrom_rundt_godtas(service):
    assert service.registrer("  ingrid@eksempel.no ", PASSORD, True).epost == "ingrid@eksempel.no"


@pytest.mark.parametrize(
    ("passord", "grunn"),
    [
        ("", "for_kort"),
        ("1234567", "for_kort"),
        ("æøå1", "for_kort"),
        ("æøåæøåæ", "for_kort"),  # 7 tegn, 14 byte: minimum telles i tegn
        ("a" * 73, "for_langt"),
        ("æ" * 37, "for_langt"),  # 74 byte, 37 tegn
        ("😀" * 19, "for_langt"),  # 76 byte, 19 tegn
        ("abc\udcffdefgh", "ugyldig"),
    ],
)
def test_passord_maa_vaere_8_til_72_byte(service, passord, grunn):
    feil = _feil(lambda: service.registrer(EPOST, passord, True))
    assert (feil.kode, feil.felt) == (Feilkode.UGYLDIG_FORESPORSEL, "passord")
    assert feil.detaljer == {"grunn": grunn}


@pytest.mark.parametrize("passord", ["12345678", "æøåæøåæø", "a" * 72, "æ" * 36, "😀" * 18])
def test_passord_paa_grensene_godtas(service, passord):
    konto = service.registrer(EPOST, passord, True)
    assert konto.epost == "ingrid.hansen@eksempel.no"


def test_passordet_normaliseres_til_nfc_og_beholder_mellomrom(service, lagring):
    # «å» som a + ring (to kodepunkter): 9 tegn etter NFC, men 16 kodepunkter før.
    sammensatt = " " + "a\u030a" * 7 + " "
    service.registrer(EPOST, sammensatt, True)
    rad = lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    nfc = " " + "å" * 7 + " "
    assert bcrypt.checkpw(nfc.encode("utf-8"), rad.passord_hash.encode("ascii"))
    assert not bcrypt.checkpw(nfc.strip().encode("utf-8"), rad.passord_hash.encode("ascii"))


def test_sammensatt_passord_telles_etter_nfc(service):
    # 4 tegn etter NFC (8 kodepunkter før) er for kort.
    feil = _feil(lambda: service.registrer(EPOST, "a\u030a" * 4, True))
    assert feil.detaljer == {"grunn": "for_kort"}


def test_epost_i_bruk_uten_forskjell_paa_store_og_smaa_bokstaver(service, lagring):
    service.registrer("ingrid@eksempel.no", PASSORD, True)
    feil = _feil(lambda: service.registrer("  INGRID@Eksempel.NO", "annet-passord", True))
    assert (feil.kode, feil.felt) == (Feilkode.EPOST_I_BRUK, "epost")
    assert lagring.antall_kontoer() == 1


def test_lageret_avviser_duplikat_ved_samtidig_registrering(lagring):
    felles = {"epost": "a@b.no", "passord_hash": "x", "samtykke_tid": "t", "opprettet": "t"}
    lagring.opprett_konto(konto_id="1", **felles)
    feil = _feil(lambda: lagring.opprett_konto(konto_id="2", **felles))
    assert (feil.kode, feil.felt) == (Feilkode.EPOST_I_BRUK, "epost")
    assert "a@b.no" not in str(feil)


def test_annet_integritetsbrudd_blir_ikke_epost_i_bruk(lagring):
    felles = {"passord_hash": "x", "samtykke_tid": "t", "opprettet": "t"}
    lagring.opprett_konto(konto_id="1", epost="a@b.no", **felles)
    # Samme id, annen e-post: brudd på primærnøkkelen, ikke på e-posten.
    with pytest.raises(Exception) as info:
        lagring.opprett_konto(konto_id="1", epost="c@d.no", **felles)
    assert not isinstance(info.value, AppFeil)
    assert type(info.value).__name__ == "IntegrityError"


# --- Kryptering -----------------------------------------------------------------------------


def test_kryptering_tur_retur_og_feil_nokkel():
    kryptering = Kryptering(Fernet.generate_key().decode("ascii"))
    token = kryptering.krypter("CV med æøå")
    assert "CV med" not in token  # "CV" alene kan dukke opp tilfeldig i base64
    assert kryptering.krypter("CV med æøå") != token
    assert kryptering.dekrypter(token) == "CV med æøå"
    with pytest.raises(InvalidToken):
        Kryptering(Fernet.generate_key().decode("ascii")).dekrypter(token)


# --- Rute -----------------------------------------------------------------------------------


@pytest.fixture
def app(demo_innstillinger: Innstillinger):
    app = lag_app(demo_innstillinger)
    app.state.konto = KontoService(app.state.lagring, JWT, bcrypt_runder=4)
    return app


@pytest.fixture
def tk(app) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def test_post_konto_gir_201_og_lagrer_raden(app, tk):
    svar = tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True})

    assert svar.status_code == 201
    kropp = svar.json()
    assert set(kropp) == {"konto"}
    assert set(kropp["konto"]) == {"id", "epost"}
    assert kropp["konto"]["epost"] == "ingrid.hansen@eksempel.no"
    assert PASSORD not in svar.text
    assert "set-cookie" not in svar.headers

    rad = app.state.lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    assert rad.id == kropp["konto"]["id"]
    assert bcrypt.checkpw(PASSORD.encode("utf-8"), rad.passord_hash.encode("ascii"))
    tid = datetime.fromisoformat(rad.samtykke_tid)
    assert tid.utcoffset() == timedelta(0)
    assert abs(datetime.now(UTC) - tid) < timedelta(minutes=1)


def test_passordet_kanoniseres_ikke(app, tk):
    passord = "  med mellomrom  "
    tk.post("/api/konto", json={"epost": EPOST, "passord": passord, "samtykke": True})
    rad = app.state.lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    assert bcrypt.checkpw(passord.encode("utf-8"), rad.passord_hash.encode("ascii"))


@pytest.mark.parametrize("samtykke", [False, None, "true", 1])
def test_rute_uten_samtykke(tk, samtykke):
    svar = tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": samtykke})
    assert svar.status_code == 400
    assert svar.json() == {"feil": [{"kode": "SAMTYKKE_MANGLER", "felt": None, "detaljer": None}]}


def test_rute_uten_samtykkefelt(tk):
    svar = tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD})
    assert svar.status_code == 400
    assert svar.json()["feil"][0]["kode"] == "SAMTYKKE_MANGLER"


def test_rute_epost_i_bruk(tk):
    tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True})
    svar = tk.post("/api/konto", json={"epost": EPOST.upper(), "passord": PASSORD, "samtykke": True})
    assert svar.status_code == 409
    assert svar.json() == {"feil": [{"kode": "EPOST_I_BRUK", "felt": "epost", "detaljer": None}]}


def test_rute_for_langt_passord(tk):
    svar = tk.post("/api/konto", json={"epost": EPOST, "passord": "æ" * 37, "samtykke": True})
    assert svar.status_code == 400
    assert svar.json() == {
        "feil": [{"kode": "UGYLDIG_FORESPORSEL", "felt": "passord", "detaljer": {"grunn": "for_langt"}}]
    }


def test_rute_ugyldig_epost(tk):
    svar = tk.post("/api/konto", json={"epost": "ingrid@eksempel", "passord": PASSORD, "samtykke": True})
    assert svar.status_code == 400
    assert svar.json() == {
        "feil": [{"kode": "UGYLDIG_FORESPORSEL", "felt": "epost", "detaljer": {"grunn": "ugyldig"}}]
    }
    assert "ingrid@eksempel" not in svar.text


@pytest.mark.parametrize(
    ("kropp", "felt"),
    [
        ({"epost": "a" * 310 + "@eksempel.no", "passord": PASSORD, "samtykke": True}, "epost"),
        ({"epost": EPOST, "passord": "x" * 1025, "samtykke": True}, "passord"),
    ],
)
def test_rute_avviser_for_store_felt(tk, kropp, felt):
    svar = tk.post("/api/konto", json=kropp)
    assert svar.status_code == 400
    assert svar.json() == {"feil": [{"kode": "UGYLDIG_FORESPORSEL", "felt": felt, "detaljer": None}]}


def test_tjenesten_fra_lag_app_bruker_kostnad_12(demo_innstillinger):
    app = lag_app(demo_innstillinger)
    svar = TestClient(app).post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True})
    assert svar.status_code == 201
    rad = app.state.lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    assert rad.passord_hash.startswith("$2b$12$")


def test_databasefeil_gir_intern_feil_uten_adresse_i_loggen(demo_innstillinger, tmp_path, caplog, capsys):
    fil = tmp_path / "app.db"
    lagring = apne_lagring(fil, demo_innstillinger.encryption_key, ny_fil=False)
    # Tabellen forsvinner under appen: neste spørring gir OperationalError.
    with closing(sqlite3.connect(fil)) as tilkobling:
        tilkobling.execute("DROP TABLE konto")
        tilkobling.commit()
    app = lag_app(demo_innstillinger, lagring=lagring)
    app.state.konto = KontoService(lagring, JWT, bcrypt_runder=4)
    with caplog.at_level(logging.DEBUG):
        svar = TestClient(app, raise_server_exceptions=False).post(
            "/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True}
        )
    lagring.lukk()
    assert svar.status_code == 500
    assert svar.json() == {"feil": [{"kode": "INTERN_FEIL", "felt": None, "detaljer": None}]}
    utskrift = capsys.readouterr()
    alt = "\n".join(
        f"{r.getMessage()} {r.exc_text or ''}" for r in caplog.records if not r.name.startswith("httpx")
    ) + utskrift.out + utskrift.err
    assert "feilkode=INTERN_FEIL" in alt
    for bit in (EPOST, EPOST.lower(), PASSORD):
        assert bit not in alt


def test_appen_lukker_lagringen_ved_avslutning(demo_innstillinger, monkeypatch):
    app = lag_app(demo_innstillinger)
    lukket = []
    monkeypatch.setattr(app.state.lagring, "lukk", lambda: lukket.append(True))
    with TestClient(app):
        assert lukket == []
    assert lukket == [True]


def test_rute_kort_passord(tk):
    svar = tk.post("/api/konto", json={"epost": EPOST, "passord": "kort", "samtykke": True})
    assert svar.status_code == 400
    assert svar.json() == {
        "feil": [{"kode": "UGYLDIG_FORESPORSEL", "felt": "passord", "detaljer": {"grunn": "for_kort"}}]
    }
    assert "kort" not in svar.text.replace("for_kort", "")


@pytest.mark.parametrize(
    ("kropp", "felt"),
    [
        ({"passord": PASSORD, "samtykke": True}, "epost"),
        ({"epost": EPOST, "samtykke": True}, "passord"),
        ({"epost": 42, "passord": PASSORD, "samtykke": True}, "epost"),
        ({"epost": EPOST, "passord": PASSORD, "samtykke": True, "rolle": "admin"}, None),
    ],
)
def test_rute_ugyldig_kropp(tk, kropp, felt):
    svar = tk.post("/api/konto", json=kropp)
    assert svar.status_code == 400
    assert svar.json()["feil"][0]["kode"] == "UGYLDIG_FORESPORSEL"
    assert svar.json()["feil"][0]["felt"] == felt
    assert PASSORD not in svar.text


def test_ingen_epost_eller_passord_i_loggen(tk, caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True})
        tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True})
        tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": False})
        tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True, "x": 1})
    utskrift = capsys.readouterr()
    alt = "\n".join(
        f"{r.getMessage()} {r.exc_text or ''}" for r in caplog.records if not r.name.startswith("httpx")
    ) + utskrift.out + utskrift.err
    for bit in (PASSORD, EPOST, EPOST.lower(), "Ingrid"):
        assert bit not in alt
    assert "feilkode=EPOST_I_BRUK" in alt
    assert "feilkode=SAMTYKKE_MANGLER" in alt


# --- Databasefila (AD-14) -------------------------------------------------------------------


def _innstillinger_med_fil(innstillinger: Innstillinger, fil: Path) -> Innstillinger:
    return replace(innstillinger, database_fil=fil)


def _kontoer_i_fil(fil: Path) -> list[tuple[str, str]]:
    # `with sqlite3.connect` lukker ikke tilkoblingen; da kan ikke fila slettes på Windows.
    with closing(sqlite3.connect(fil)) as tilkobling:
        return tilkobling.execute("SELECT epost, passord_hash FROM konto").fetchall()


def test_demomodus_lager_databasefila_paa_nytt(demo_innstillinger, tmp_path):
    fil = tmp_path / "demo.db"
    innstillinger = _innstillinger_med_fil(demo_innstillinger, fil)

    forste = BYGG_LAGRING_PA_FIL(innstillinger)
    KontoService(forste, JWT, bcrypt_runder=4).registrer(EPOST, PASSORD, True)
    forste.lukk()
    kontoer = _kontoer_i_fil(fil)
    assert [e for e, _ in kontoer] == ["ingrid.hansen@eksempel.no"]
    assert PASSORD not in kontoer[0][1]

    andre = BYGG_LAGRING_PA_FIL(innstillinger)
    assert andre.antall_kontoer() == 0
    andre.lukk()


def test_normal_modus_beholder_databasefila(gyldig_miljo, tom_env_fil, tmp_path):
    from app.config import les_innstillinger

    fil = tmp_path / "app.db"
    innstillinger = _innstillinger_med_fil(les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil), fil)
    forste = BYGG_LAGRING_PA_FIL(innstillinger)
    KontoService(forste, JWT, bcrypt_runder=4).registrer(EPOST, PASSORD, True)
    forste.lukk()

    andre = BYGG_LAGRING_PA_FIL(innstillinger)
    assert andre.antall_kontoer() == 1
    andre.lukk()


def test_last_databasefil_gir_oppstartfeil(demo_innstillinger, tmp_path, monkeypatch):
    fil = tmp_path / "demo.db"
    fil.write_bytes(b"")

    def nekt(self, missing_ok=False):
        raise PermissionError("låst")

    monkeypatch.setattr(Path, "unlink", nekt)
    with pytest.raises(OppstartFeil) as info:
        BYGG_LAGRING_PA_FIL(_innstillinger_med_fil(demo_innstillinger, fil))
    assert "demo.db" in str(info.value)


def test_odelagt_databasefil_gir_oppstartfeil(gyldig_miljo, tom_env_fil, tmp_path):
    from app.config import les_innstillinger

    fil = tmp_path / "app.db"
    fil.write_bytes(b"dette er ikke en SQLite-database" * 100)
    innstillinger = _innstillinger_med_fil(les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil), fil)
    with pytest.raises(OppstartFeil) as info:
        BYGG_LAGRING_PA_FIL(innstillinger)
    assert "app.db" in str(info.value)
    assert "kunne ikke" in str(info.value)


def test_testene_bruker_database_i_minnet(demo_innstillinger):
    # Autouse-fiksturen i conftest gjør at ingen app i testene rører fila i backend/.
    app = lag_app(demo_innstillinger)
    assert str(app.state.lagring._motor.url) == "sqlite://"
