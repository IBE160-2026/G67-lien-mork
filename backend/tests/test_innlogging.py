"""Story 4.2: logge inn og ut (FR-18, AD-13)."""

import logging
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.adapters.lagring import apne_lagring
from app.api.avhengigheter import OKT_COOKIE
from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services import konto as konto_modul
from app.services.konto import KontoService

EPOST = "Ingrid.Hansen@Eksempel.no"
PASSORD = "hemmelig-passord-42"
JWT = "s" * 64
ANNEN_JWT = "a" * 64
SJU_DAGER = 7 * 24 * 3600


class Klokke:
    """Klokke som kan stilles frem i testene."""

    def __init__(self, tid: datetime) -> None:
        self.tid = tid

    def __call__(self) -> datetime:
        return self.tid


@pytest.fixture
def lagring():
    return apne_lagring(None, Fernet.generate_key().decode("ascii"), ny_fil=False)


@pytest.fixture
def klokke() -> Klokke:
    return Klokke(datetime.now(UTC).replace(microsecond=0))


@pytest.fixture
def service(lagring, klokke) -> KontoService:
    service = KontoService(lagring, JWT, klokke=klokke, bcrypt_runder=4)
    service.registrer(EPOST, PASSORD, True)
    return service


def _feil(funksjon) -> AppFeil:
    with pytest.raises(AppFeil) as info:
        funksjon()
    return info.value


# --- Service: innlogging --------------------------------------------------------------------


def test_logg_inn_gir_kontoen_uten_forskjell_paa_store_og_smaa_bokstaver(service, lagring):
    konto = service.logg_inn("  INGRID.hansen@eksempel.NO ", PASSORD)
    assert konto.epost == "ingrid.hansen@eksempel.no"
    assert konto.id == lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no").id


def test_passordet_normaliseres_til_nfc_ved_innlogging(lagring, klokke):
    service = KontoService(lagring, JWT, klokke=klokke, bcrypt_runder=4)
    service.registrer(EPOST, "blåbærsyltetøy", True)  # NFC
    assert service.logg_inn(EPOST, "blåbærsyltetøy").epost  # NFD: samme passord


@pytest.mark.parametrize(
    ("epost", "passord"),
    [
        (EPOST, "feil-passord-42"),
        ("ukjent@eksempel.no", PASSORD),
        ("ukjent@eksempel.no", "feil-passord-42"),
        (EPOST, ""),
        ("", ""),
        (EPOST, PASSORD + " "),
        (EPOST, "x" * 73),
        (EPOST, "æ" * 40),  # 80 byte
        (EPOST, "\ud800hemmelig"),
    ],
)
def test_feil_innlogging_er_alltid_lik(service, epost, passord):
    feil = _feil(lambda: service.logg_inn(epost, passord))
    assert feil.kode is Feilkode.FEIL_INNLOGGING
    assert feil.felt is None
    assert feil.detaljer is None


@pytest.mark.parametrize(
    ("epost", "passord"),
    [(EPOST, PASSORD), (EPOST, "feil-passord-42"), ("ukjent@eksempel.no", PASSORD), (EPOST, "x" * 100)],
)
def test_alltid_noyaktig_en_bcrypt_sjekk(service, monkeypatch, epost, passord):
    """Ukjent adresse og ubrukelig passord gjør samme arbeid som et ekte forsøk."""
    kall: list[bytes] = []
    ekte = bcrypt.checkpw

    def spion(passord_byte: bytes, hash_: bytes) -> bool:
        kall.append(hash_)
        return ekte(passord_byte, hash_)

    monkeypatch.setattr(konto_modul.bcrypt, "checkpw", spion)
    try:
        service.logg_inn(epost, passord)
    except AppFeil:
        pass
    assert len(kall) == 1
    # Stedfortrederen har samme kostnad som de ekte hashene.
    assert kall[0].startswith(b"$2b$04$")


def test_stedfortrederen_lages_i_konstruktoren_med_samme_kostnad(lagring, klokke, monkeypatch):
    service = KontoService(lagring, JWT, klokke=klokke, bcrypt_runder=4)
    assert service._stedfortreder.startswith(b"$2b$04$")
    forste = service._stedfortreder
    laget: list[int] = []
    monkeypatch.setattr(konto_modul.bcrypt, "hashpw", lambda *a: laget.append(1) or b"")
    for _ in range(2):
        _feil(lambda: service.logg_inn("ukjent@eksempel.no", PASSORD))
    assert laget == []
    assert service._stedfortreder is forste


def test_odelagt_hash_i_lagringen_gir_feil_innlogging(klokke):
    class Lager:
        def finn_konto_med_epost(self, epost):
            return type("Rad", (), {"id": "x", "epost": epost, "passord_hash": "ikke-en-hash"})()

    service = KontoService(Lager(), JWT, klokke=klokke, bcrypt_runder=4)  # type: ignore[arg-type]
    assert _feil(lambda: service.logg_inn(EPOST, PASSORD)).kode is Feilkode.FEIL_INNLOGGING


# --- Service: token -------------------------------------------------------------------------


def test_token_har_sub_iat_og_exp_om_sju_dager(service, klokke):
    konto = service.logg_inn(EPOST, PASSORD)
    token = service.lag_token(konto.id)
    innhold = jwt.decode(token, JWT, algorithms=["HS256"])
    assert set(innhold) == {"sub", "iat", "exp"}
    assert innhold["sub"] == konto.id
    assert innhold["iat"] == int(klokke.tid.timestamp())
    assert innhold["exp"] - innhold["iat"] == SJU_DAGER
    assert jwt.get_unverified_header(token)["alg"] == "HS256"
    assert service.konto_fra_token(token) == konto


def test_utlopt_token_gir_ikke_innlogget(service, klokke):
    konto = service.logg_inn(EPOST, PASSORD)
    token = service.lag_token(konto.id)
    klokke.tid += timedelta(days=7) - timedelta(seconds=1)
    assert service.konto_fra_token(token) == konto
    klokke.tid += timedelta(seconds=1)
    assert _feil(lambda: service.konto_fra_token(token)).kode is Feilkode.IKKE_INNLOGGET


@pytest.mark.parametrize(("forskyvning", "godtatt"), [(60, True), (61, False)])
def test_iat_kan_vaere_hoyst_60_sekunder_frem(service, klokke, forskyvning, godtatt):
    konto = service.logg_inn(EPOST, PASSORD)
    klokke.tid += timedelta(seconds=forskyvning)
    token = service.lag_token(konto.id)
    klokke.tid -= timedelta(seconds=forskyvning)
    if godtatt:
        assert service.konto_fra_token(token) == konto
    else:
        assert _feil(lambda: service.konto_fra_token(token)).kode is Feilkode.IKKE_INNLOGGET


def test_token_fra_fremtiden_gir_ikke_innlogget(service, klokke):
    konto = service.logg_inn(EPOST, PASSORD)
    klokke.tid += timedelta(hours=1)
    token = service.lag_token(konto.id)
    klokke.tid -= timedelta(hours=1)
    assert _feil(lambda: service.konto_fra_token(token)).kode is Feilkode.IKKE_INNLOGGET


def _forfalskede(konto_id: str, na: datetime) -> list[str]:
    iat, exp = int(na.timestamp()), int((na + timedelta(days=7)).timestamp())
    gyldig = {"sub": konto_id, "iat": iat, "exp": exp}
    return [
        jwt.encode(gyldig, ANNEN_JWT, algorithm="HS256"),  # feil hemmelighet
        jwt.encode(gyldig, JWT, algorithm="HS512"),  # annen algoritme
        jwt.encode(gyldig, None, algorithm="none"),  # usignert
        jwt.encode({"iat": iat, "exp": exp}, JWT, algorithm="HS256"),  # uten sub
        jwt.encode({"sub": konto_id, "iat": iat}, JWT, algorithm="HS256"),  # uten exp
        jwt.encode({"sub": konto_id, "exp": exp}, JWT, algorithm="HS256"),  # uten iat
        jwt.encode({**gyldig, "sub": ""}, JWT, algorithm="HS256"),
        jwt.encode({**gyldig, "exp": str(exp)}, JWT, algorithm="HS256"),  # exp som tekst
        jwt.encode({**gyldig, "sub": 42}, JWT, algorithm="HS256"),  # sub som tall
        jwt.encode({**gyldig, "sub": "finnes-ikke"}, JWT, algorithm="HS256"),
        jwt.encode(gyldig, JWT, algorithm="HS256")[:-2] + "xx",  # endret signatur
        "ikke-et-token",
        "",
    ]


def test_forfalsket_token_gir_ikke_innlogget(service, klokke):
    konto = service.logg_inn(EPOST, PASSORD)
    for token in _forfalskede(konto.id, klokke.tid):
        assert _feil(lambda t=token: service.konto_fra_token(t)).kode is Feilkode.IKKE_INNLOGGET, token


def test_token_for_slettet_konto_gir_ikke_innlogget(tmp_path, klokke):
    fil = tmp_path / "app.db"
    lagring = apne_lagring(fil, Fernet.generate_key().decode("ascii"), ny_fil=False)
    service = KontoService(lagring, JWT, klokke=klokke, bcrypt_runder=4)
    konto = service.registrer(EPOST, PASSORD, True)
    token = service.lag_token(konto.id)
    assert service.konto_fra_token(token) == konto
    with closing(sqlite3.connect(fil)) as tilkobling:
        tilkobling.execute("DELETE FROM konto")
        tilkobling.commit()
    assert _feil(lambda: service.konto_fra_token(token)).kode is Feilkode.IKKE_INNLOGGET
    assert _feil(lambda: service.hent_konto(konto.id)).kode is Feilkode.IKKE_INNLOGGET
    lagring.lukk()


def test_service_krever_jwt_hemmelighet(lagring):
    with pytest.raises(ValueError):
        KontoService(lagring, "")


# --- Ruter ----------------------------------------------------------------------------------


@pytest.fixture
def app(demo_innstillinger: Innstillinger):
    app = lag_app(demo_innstillinger)
    app.state.konto = KontoService(app.state.lagring, demo_innstillinger.jwt_secret, bcrypt_runder=4)
    app.state.konto.registrer(EPOST, PASSORD, True)
    return app


@pytest.fixture
def tk(app) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def _logg_inn(tk: TestClient, epost: str = EPOST, passord: str = PASSORD):
    return tk.post("/api/konto/logg-inn", json={"epost": epost, "passord": passord})


def _cookie_deler(svar) -> tuple[str, dict[str, str]]:
    (hode,) = svar.headers.get_list("set-cookie")
    forste, *resten = [d.strip() for d in hode.split(";")]
    flagg = {}
    for del_ in resten:
        navn, _, verdi = del_.partition("=")
        flagg[navn.lower()] = verdi
    return forste, flagg


def test_logg_inn_setter_httponly_cookie_med_jwt(app, tk):
    svar = _logg_inn(tk, "  ingrid.HANSEN@eksempel.no", PASSORD)

    assert svar.status_code == 200
    rad = app.state.lagring.finn_konto_med_epost("ingrid.hansen@eksempel.no")
    assert svar.json() == {"konto": {"id": rad.id, "epost": "ingrid.hansen@eksempel.no"}}
    assert PASSORD not in svar.text

    forste, flagg = _cookie_deler(svar)
    navn, _, token = forste.partition("=")
    assert navn == OKT_COOKIE == "seksti_sju_okt"
    assert token not in svar.text  # Tokenet står bare i cookien, aldri i kroppen.
    assert "httponly" in flagg
    assert flagg["samesite"].lower() == "strict"
    assert flagg["path"] == "/"
    assert flagg["max-age"] == str(SJU_DAGER)
    # Appen kjører bare på http://localhost, så cookien kan ikke kreve https.
    assert "secure" not in flagg

    innhold = jwt.decode(token, app.state.innstillinger.jwt_secret, algorithms=["HS256"])
    assert innhold["sub"] == rad.id
    assert innhold["exp"] - innhold["iat"] == SJU_DAGER


def test_feil_passord_og_ukjent_epost_gir_identisk_svar(tk):
    svar = [
        _logg_inn(tk, EPOST, "feil-passord-42"),
        _logg_inn(tk, "ukjent@eksempel.no", PASSORD),
        _logg_inn(tk, "ukjent@eksempel.no", "feil-passord-42"),
        _logg_inn(tk, EPOST, ""),
        _logg_inn(tk, "", ""),
    ]
    forventet = {"feil": [{"kode": "FEIL_INNLOGGING", "felt": None, "detaljer": None}]}
    for s in svar:
        assert s.status_code == 401
        assert s.json() == forventet
        assert "set-cookie" not in s.headers
    # Samme hoder (utenom `date`) og byte-lik kropp.
    hoder = [{k: v for k, v in s.headers.items() if k != "date"} for s in svar]
    assert all(h == hoder[0] for h in hoder)
    assert len({s.content for s in svar}) == 1


@pytest.mark.parametrize(
    ("kropp", "felt"),
    [
        ({"epost": EPOST}, "passord"),
        ({"passord": PASSORD}, "epost"),
        ({"epost": "a" * 321, "passord": PASSORD}, "epost"),
        ({"epost": EPOST, "passord": "x" * 1025}, "passord"),
        ({"epost": EPOST, "passord": PASSORD, "ekstra": 1}, None),
    ],
)
def test_logg_inn_med_ugyldig_kropp(tk, kropp, felt):
    svar = tk.post("/api/konto/logg-inn", json=kropp)
    assert svar.status_code == 400
    assert svar.json()["feil"][0]["kode"] == "UGYLDIG_FORESPORSEL"
    assert svar.json()["feil"][0]["felt"] == felt
    assert "set-cookie" not in svar.headers


def test_meg_uten_cookie_gir_ikke_innlogget(tk):
    svar = tk.get("/api/konto/meg")
    assert svar.status_code == 401
    assert svar.json() == {"feil": [{"kode": "IKKE_INNLOGGET", "felt": None, "detaljer": None}]}


def test_meg_etter_innlogging_og_utlogging(tk):
    konto = _logg_inn(tk).json()["konto"]

    meg = tk.get("/api/konto/meg")
    assert meg.status_code == 200
    assert meg.json() == {"konto": konto}

    ut = tk.post("/api/konto/logg-ut")
    assert ut.status_code == 204
    assert ut.content == b""
    forste, flagg = _cookie_deler(ut)
    assert forste.startswith(f"{OKT_COOKIE}=")
    assert flagg["max-age"] == "0"
    assert flagg["path"] == "/"
    assert "httponly" in flagg
    assert flagg["samesite"].lower() == "strict"

    assert OKT_COOKIE not in tk.cookies
    assert tk.get("/api/konto/meg").status_code == 401


def test_logg_ut_virker_uten_okt(tk):
    svar = tk.post("/api/konto/logg-ut")
    assert svar.status_code == 204
    assert svar.headers["set-cookie"].startswith(f"{OKT_COOKIE}=")


def test_utlopt_cookie_gir_ikke_innlogget(app, tk):
    konto = _logg_inn(tk).json()["konto"]
    gammel = datetime.now(UTC) - timedelta(days=8)
    token = KontoService(
        app.state.lagring, app.state.innstillinger.jwt_secret, klokke=lambda: gammel
    ).lag_token(konto["id"])
    tk.cookies.clear()
    tk.cookies.set(OKT_COOKIE, token)
    svar = tk.get("/api/konto/meg")
    assert svar.status_code == 401
    assert svar.json()["feil"][0]["kode"] == "IKKE_INNLOGGET"


def test_forfalsket_cookie_gir_ikke_innlogget(app, tk):
    konto = _logg_inn(tk).json()["konto"]
    for token in _forfalskede(konto["id"], datetime.now(UTC)):
        tk.cookies.clear()
        tk.cookies.set(OKT_COOKIE, token)
        svar = tk.get("/api/konto/meg")
        assert svar.status_code == 401, token
        assert svar.json()["feil"][0]["kode"] == "IKKE_INNLOGGET"


def test_cookie_for_slettet_konto_gir_ikke_innlogget(demo_innstillinger, tmp_path):
    fil = tmp_path / "app.db"
    lagring = apne_lagring(fil, demo_innstillinger.encryption_key, ny_fil=False)
    app = lag_app(demo_innstillinger, lagring=lagring)
    app.state.konto = KontoService(lagring, demo_innstillinger.jwt_secret, bcrypt_runder=4)
    app.state.konto.registrer(EPOST, PASSORD, True)
    tk = TestClient(app, raise_server_exceptions=False)
    assert _logg_inn(tk).status_code == 200
    assert tk.get("/api/konto/meg").status_code == 200

    with closing(sqlite3.connect(fil)) as tilkobling:
        tilkobling.execute("DELETE FROM konto")
        tilkobling.commit()
    svar = tk.get("/api/konto/meg")
    lagring.lukk()
    assert svar.status_code == 401
    assert svar.json()["feil"][0]["kode"] == "IKKE_INNLOGGET"


def test_token_fra_en_annen_jwt_hemmelighet_virker_ikke(app, tk, demo_innstillinger):
    """En omstart i demomodus lager ny hemmelighet; gamle cookies blir da ugyldige."""
    konto = _logg_inn(tk).json()["konto"]
    token = KontoService(app.state.lagring, ANNEN_JWT).lag_token(konto["id"])
    tk.cookies.clear()
    tk.cookies.set(OKT_COOKIE, token)
    assert tk.get("/api/konto/meg").status_code == 401


def test_lag_app_bruker_jwt_hemmeligheten_fra_innstillingene(demo_innstillinger):
    app = lag_app(demo_innstillinger)
    tk = TestClient(app)
    assert tk.post("/api/konto", json={"epost": EPOST, "passord": PASSORD, "samtykke": True}).status_code == 201
    svar = _logg_inn(tk)
    assert svar.status_code == 200
    token = svar.cookies[OKT_COOKIE]
    assert jwt.decode(token, demo_innstillinger.jwt_secret, algorithms=["HS256"])["sub"]


def test_ingen_epost_passord_eller_token_i_loggen(tk, caplog, capsys):
    with caplog.at_level(logging.DEBUG):
        token = _logg_inn(tk).cookies[OKT_COOKIE]
        _logg_inn(tk, EPOST, "feil-passord-42")
        _logg_inn(tk, "ukjent@eksempel.no", PASSORD)
        tk.get("/api/konto/meg")
        tk.post("/api/konto/logg-ut")
        tk.get("/api/konto/meg")
    utskrift = capsys.readouterr()
    alt = (
        "\n".join(
            f"{r.getMessage()} {r.exc_text or ''}" for r in caplog.records if not r.name.startswith("httpx")
        )
        + utskrift.out
        + utskrift.err
    )
    assert "feilkode=FEIL_INNLOGGING" in alt
    assert "feilkode=IKKE_INNLOGGET" in alt
    for bit in (EPOST, EPOST.lower(), "ukjent@eksempel.no", PASSORD, "feil-passord-42", token):
        assert bit not in alt
