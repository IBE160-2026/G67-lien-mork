import logging

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.config import Innstillinger
from app.logg import LOGGER_NAVN, UKJENT_RUTE
from app.main import lag_app

CV_SETNING = "Jeg ledet budsjettarbeidet i Molde kommune fra 2021 til 2024"


class Inndata(BaseModel):
    cv: str


def test_logg_har_ingen_persondata(demo_innstillinger: Innstillinger, caplog, capsys):
    app = lag_app(demo_innstillinger)

    @app.post("/api/test/cv")
    def cv_rute(inndata: Inndata) -> None:
        raise RuntimeError(inndata.cv)

    @app.post("/api/test/streng")
    def streng(inndata: Inndata) -> dict[str, str]:
        return {"ok": "ja"}

    tk = TestClient(app, raise_server_exceptions=False)
    with caplog.at_level(logging.DEBUG):
        a = tk.post("/api/test/cv?sok=budsjettarbeidet", json={"cv": CV_SETNING})
        b = tk.post("/api/test/streng", json={"cv": ["ikke", CV_SETNING]})
        c = tk.get("/api/status")

    assert a.status_code == 500
    assert b.status_code == 400
    assert c.status_code == 200
    for svar in (a, b):
        assert CV_SETNING not in svar.text

    utskrift = capsys.readouterr()
    # Testklienten (httpx) logger selv hele URL-en; den er ikke en del av appen.
    appens_logg = "\n".join(
        f"{r.name} {r.getMessage()} {r.exc_text or ''}"
        for r in caplog.records
        if not r.name.startswith("httpx")
    )
    alt = appens_logg + utskrift.out + utskrift.err
    for bit in (CV_SETNING, "budsjettarbeidet", "Molde kommune"):
        assert bit not in alt
    assert not any(r.exc_info for r in caplog.records), "ingen traceback skal logges"

    linjer = [r.getMessage() for r in caplog.records if r.name == LOGGER_NAVN]
    assert any(
        "rute=/api/test/cv" in linje and "status=500" in linje and "feilkode=INTERN_FEIL" in linje
        for linje in linjer
    )
    assert any("status=400" in linje and "feilkode=UGYLDIG_FORESPORSEL" in linje for linje in linjer)
    assert any(
        "metode=GET rute=/api/status status=200" in linje and "feilkode=-" in linje
        for linje in linjer
    )
    assert all("varighet_ms=" in linje for linje in linjer)


def test_logg_bruker_rutemonster_og_aldri_stien(demo_innstillinger: Innstillinger, caplog, capsys):
    app = lag_app(demo_innstillinger)

    @app.get("/api/test/{id}")
    def med_id(id: str) -> dict[str, str]:
        return {"ok": "ja"}

    tk = TestClient(app, raise_server_exceptions=False)
    with caplog.at_level(logging.INFO, logger=LOGGER_NAVN):
        assert tk.get("/api/test/MARKOR-ID-4242").status_code == 200
        assert tk.get("/api/finnes-ikke/MARKOR-STI-7777").status_code == 404

    linjer = [r.getMessage() for r in caplog.records if r.name == LOGGER_NAVN]
    utskrift = capsys.readouterr()
    alt = "\n".join(linjer) + utskrift.out + utskrift.err
    assert "MARKOR-ID-4242" not in alt
    assert "MARKOR-STI-7777" not in alt
    assert any("rute=/api/test/{id} status=200" in linje for linje in linjer)
    assert any(
        f"rute={UKJENT_RUTE} status=404" in linje and "feilkode=IKKE_FUNNET" in linje
        for linje in linjer
    )
