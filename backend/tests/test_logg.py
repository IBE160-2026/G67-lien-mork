import logging
import re

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testsett
from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.logg import LOGGER_NAVN, UKJENT_RUTE
from app.main import lag_app
from app.services.analyse import MAKS_ANNONSE, AnalyseService
from app.services.grenser import IngenGrenser
from tests.innspilt import innspilte_nokkelord
from tests.spion import SpionPort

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


def _setninger(tekst: str) -> list[str]:
    """Setninger og linjer med minst fire ord fra teksten."""
    deler = re.split(r"[.!?\n]", tekst)
    return [d.strip(" -*•") for d in deler if len(d.split()) >= 4]


def test_analyse_logger_ingen_tekst(demo_innstillinger: Innstillinger, caplog, capsys):
    """AD-17: en kjent CV, en for lang annonse og et ugyldig svar fra språkmodellen."""
    par = next(p for p in Testsett().alle_testpar() if p.id == "01-okonomi")
    for_lang = (par.annonse + "\n") * (MAKS_ANNONSE // len(par.annonse) + 2)

    app = lag_app(demo_innstillinger)
    tk = TestClient(app, raise_server_exceptions=False)
    spion = SpionPort(feil=[AppFeil(Feilkode.UGYLDIG_SVAR)] * 2)
    feil_app = lag_app(demo_innstillinger)
    feil_app.state.analyse = AnalyseService(
        spion, IngenGrenser(), demo_innstillinger, PROMPT_VERSJON
    )
    feil_tk = TestClient(feil_app, raise_server_exceptions=False)

    with caplog.at_level(logging.DEBUG):
        ok = tk.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse})
        lang = tk.post("/api/analyse", json={"cv": par.cv, "annonse": for_lang})
        ugyldig = feil_tk.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse})

    assert ok.status_code == 200
    assert lang.status_code == 400
    assert ugyldig.status_code == 502
    assert len(spion.kall) == 2

    utskrift = capsys.readouterr()
    appens_logg = "\n".join(
        f"{r.name} {r.getMessage()} {r.exc_text or ''}"
        for r in caplog.records
        if not r.name.startswith("httpx")
    )
    alt = appens_logg + utskrift.out + utskrift.err
    setninger = _setninger(par.cv) + _setninger(par.annonse)
    assert len(setninger) > 10
    for setning in setninger:
        assert setning not in alt
    nokkelord = innspilte_nokkelord(Testsett(), par)
    assert nokkelord
    alt_smatt = alt.lower()
    for ord_ in nokkelord:
        assert ord_.lower() not in alt_smatt, ord_

    linjer = [r.getMessage() for r in caplog.records if r.name == LOGGER_NAVN]
    assert any("rute=/api/analyse status=200" in linje for linje in linjer)
    assert any("status=400" in linje and "feilkode=ANNONSE_FOR_LANG" in linje for linje in linjer)
    assert any("status=502" in linje and "feilkode=UGYLDIG_SVAR" in linje for linje in linjer)
