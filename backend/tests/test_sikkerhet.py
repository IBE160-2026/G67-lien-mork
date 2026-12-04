"""Story 4.7: sikkerhetstestene for SM-9 (NFR-6, NFR-7, FR-22, AD-12, AD-13, AD-17).

Gjennom hele appen i demomodus med databasen i en fil:

- innholdet kan ikke leses rett fra databasen: ingen setning fra CV-en, stillingsannonsen,
  analyseresultatet eller trinn 2-teksten, og verken analysenavnet eller navnet i CV-en, står
  i klartekst i noen tekstkolonne i `konto`, `lagret_cv` eller `analyse`;
- passordet er lagret som en bcrypt-hash;
- registrering, innlogging, analyse, trinn 2 og lagring av en kjent CV etterlater ingen setning
  fra CV-en og ingen e-postadresse i loggen;
- Mine data har like mange CV-er og analyser som databasen.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.adapters.testsett import Testpar, Testsett
from app.logg import LOGGER_NAVN
from tests.kontoapp import PASSORD, KontoApp, bygg_kontoapp, konto_id, lagre

ANALYSENAVN = "Hemmelig analysenavn for sikkerhetstesten"


@pytest.fixture(scope="module")
def par() -> dict[str, Testpar]:
    return {p.id: p for p in Testsett().alle_testpar()}


@pytest.fixture(scope="module")
def app_(tmp_path_factory: pytest.TempPathFactory):
    kontoapp = bygg_kontoapp(tmp_path_factory.mktemp("sikkerhet"), "sikkerhet")
    yield kontoapp
    kontoapp.app.state.lagring.lukk()


def _setninger(tekst: str) -> list[str]:
    """Linjer fra teksten som er lange nok til å være en setning (med mellomrom, så de aldri
    kan stå i et base64-token ved et tilfelle), uten Markdown-tegn først."""
    linjer = (linje.strip().lstrip("#-*> ").strip("* ") for linje in tekst.splitlines())
    return [linje for linje in linjer if len(linje) >= 25 and " " in linje]


def _strenger(verdi: Any) -> Iterator[str]:
    if isinstance(verdi, str):
        yield verdi
    elif isinstance(verdi, dict):
        for v in verdi.values():
            yield from _strenger(v)
    elif isinstance(verdi, list):
        for v in verdi:
            yield from _strenger(v)


def _sitattekst(sitat: dict | None) -> str:
    return "" if sitat is None else "".join(d["tekst"] for d in sitat["deler"])


def _lagre_med_trinn2(klient: TestClient, p: Testpar, navn: str) -> tuple[dict, dict, dict]:
    """Analyserer, lager trinn 2 (Skriv om) og lagrer; gir (analysen, trinn 2, lagret)."""
    analyse = klient.post("/api/analyse", json={"cv": p.cv, "annonse": p.annonse}).json()
    nokkelord = [n["tekst"] for n in analyse["nokkelord"]]
    forbedre = klient.post(
        "/api/forbedre",
        json={
            "cv": p.cv,
            "annonse": p.annonse,
            "nokkelord": nokkelord,
            "nokkelord_token": analyse["nokkelord_token"],
            "skrivemodus": "skriv_om",
        },
    )
    assert forbedre.status_code == 200
    trinn2 = forbedre.json()
    svar = klient.post(
        "/api/analyser",
        json={
            "navn": navn,
            "cv": p.cv,
            "annonse": p.annonse,
            "nokkelord": nokkelord,
            "nokkelord_token": analyse["nokkelord_token"],
            "trinn2": trinn2,
        },
    )
    assert svar.status_code == 201
    return analyse, trinn2, svar.json()


def _tekstkolonner(app_: KontoApp) -> list[str]:
    """Alle tekstverdier i alle tabellene i databasen, rå (også tabeller som kommer til senere)."""
    tabeller = [t for (t,) in app_.sql("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    assert {"konto", "lagret_cv", "analyse"} <= set(tabeller)
    verdier: list[str] = []
    for tabell in tabeller:
        for rad in app_.sql(f"SELECT * FROM {tabell}"):
            verdier.extend(v for v in rad if isinstance(v, str))
    return verdier


def test_innholdet_kan_ikke_leses_rett_fra_databasen(app_, par):
    p = par["01-okonomi"]
    klient = app_.ny_klient()
    analyse, trinn2, lagret = _lagre_med_trinn2(klient, p, ANALYSENAVN)

    cv_setninger = _setninger(p.cv)
    annonse_setninger = _setninger(p.annonse)
    resultat_setninger = [
        s
        for n in analyse["nokkelord"]
        for s in (_sitattekst(n["sitat"]), _sitattekst(n["annonse_sitat"]))
        if len(s) >= 25 and " " in s
    ]
    trinn2_setninger = [s for s in _strenger(trinn2) if len(s) >= 25 and " " in s]
    personnavn = p.cv.strip().splitlines()[0].lstrip("# ").strip()
    assert cv_setninger and annonse_setninger and resultat_setninger and trinn2_setninger
    assert " " in personnavn

    hemmelig = {
        "cv": cv_setninger,
        "annonse": annonse_setninger,
        "resultat": resultat_setninger,
        "trinn2": trinn2_setninger,
        "navn": [ANALYSENAVN, personnavn, analyse["stillingstittel"]],
    }
    kolonner = _tekstkolonner(app_)
    assert kolonner
    funn = {
        hva: [s for s in setninger if any(s in verdi for verdi in kolonner)]
        for hva, setninger in hemmelig.items()
    }
    assert funn == {hva: [] for hva in hemmelig}

    # Innholdskolonnene er Fernet-tokener (base64, begynner med «gAAAAA»).
    ((cv_kryptert,),) = app_.sql("SELECT cv_kryptert FROM lagret_cv WHERE id = ?", lagret["lagret_cv_id"])
    rad = app_.sql(
        "SELECT navn_kryptert, annonse_kryptert, score_kryptert, resultat_kryptert, trinn2_kryptert "
        "FROM analyse WHERE id = ?",
        lagret["id"],
    )
    assert all(v.startswith("gAAAAA") for v in (cv_kryptert, *rad[0]))
    # Og appen leser dem tilbake uendret.
    assert klient.get(f"/api/analyser/{lagret['id']}").json()["navn"] == ANALYSENAVN


def test_passordet_er_lagret_som_bcrypt_hash(app_):
    epost = app_.ny_epost()
    app_.ny_klient(epost=epost)
    ((passord_hash,),) = app_.sql("SELECT passord_hash FROM konto WHERE epost = ?", epost)
    assert passord_hash.startswith(("$2a$", "$2b$", "$2y$"))
    assert passord_hash != PASSORD
    assert PASSORD not in passord_hash
    assert len(passord_hash) == 60


def test_ingen_cv_setning_eller_epost_i_loggen(app_, par, caplog, capsys):
    p = par["01-okonomi"]
    epost = app_.ny_epost()
    with caplog.at_level(logging.DEBUG), caplog.at_level(logging.DEBUG, logger=LOGGER_NAVN):
        # Feilveiene først: feil passord, ukjent adresse og registrering med en adresse i bruk.
        utlogget = app_.ny_klient(innlogget=False)
        registrering = {"epost": epost, "passord": PASSORD, "samtykke": True}
        assert utlogget.post("/api/konto", json=registrering).status_code == 201
        assert utlogget.post("/api/konto", json=registrering).status_code == 409
        feil_passord = {"epost": epost, "passord": "feil-passord-123"}
        assert utlogget.post("/api/konto/logg-inn", json=feil_passord).status_code == 401
        ukjent = {"epost": "ukjent-" + epost, "passord": PASSORD}
        assert utlogget.post("/api/konto/logg-inn", json=ukjent).status_code == 401
        klient = app_.ny_klient(innlogget=False)
        assert klient.post("/api/konto/logg-inn", json={"epost": epost, "passord": PASSORD}).status_code == 200
        _lagre_med_trinn2(klient, p, ANALYSENAVN)
        lagret = lagre(klient, p, ANALYSENAVN)
        assert klient.get(f"/api/analyser/{lagret['id']}").status_code == 200
        assert klient.get("/api/mine-data").status_code == 200
    utskrift = capsys.readouterr()

    assert caplog.records, "loggen skal ha linjer, ellers sier testen ingenting"
    assert any(r.name.startswith(LOGGER_NAVN) for r in caplog.records), "appens egen logger skal fanges"
    logg = "\n".join(
        f"{r.name} {r.getMessage()} {r.exc_text or ''} {r.stack_info or ''}" for r in caplog.records
    )
    alt = logg + utskrift.out + utskrift.err
    setninger = _setninger(p.cv)
    assert setninger
    assert [s for s in setninger if s in alt] == []
    assert epost not in alt
    assert epost.split("@")[0] not in alt
    assert ANALYSENAVN not in alt
    assert PASSORD not in alt
    assert "feil-passord-123" not in alt


def test_mine_data_har_like_mange_rader_som_databasen(app_, par):
    klient = app_.ny_klient()
    k = konto_id(klient)
    forste = lagre(klient, par["01-okonomi"], "En")
    lagre(klient, par["01-okonomi"], "To", lagret_cv_id=forste["lagret_cv_id"])
    lagre(klient, par["02-informatikk"], "Tre")
    lagre(klient, par["03-sykepleie"], "Fire")
    # En annen konto med egne rader påvirker ikke tellingen.
    lagre(app_.ny_klient(), par["01-okonomi"], "Annen konto")

    data = klient.get("/api/mine-data").json()
    ((analyser,),) = app_.sql("SELECT COUNT(*) FROM analyse WHERE konto_id = ?", k)
    ((cver,),) = app_.sql("SELECT COUNT(*) FROM lagret_cv WHERE konto_id = ?", k)
    assert (len(data["analyser"]), len(data["cver"])) == (analyser, cver) == (4, 3)
    assert {a["id"] for a in data["analyser"]} == {i for (i,) in app_.sql("SELECT id FROM analyse WHERE konto_id = ?", k)}
    assert {c["id"] for c in data["cver"]} == {i for (i,) in app_.sql("SELECT id FROM lagret_cv WHERE konto_id = ?", k)}
    # Svarkontrakten (`MineDataUt`) har ingen konto-id; id-en er intern og skal ikke ut.
    assert json.dumps(data).count(k) == 0
