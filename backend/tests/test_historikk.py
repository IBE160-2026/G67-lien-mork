"""Story 4.3: lagre en analyse (FR-19, NFR-6, AD-12, AD-19).

Servicen testes med lagring i minnet, demoporten og en tellende grense; rutene gjennom hele
appen i demomodus, med én app for hele modulen (kontotjenesten bruker bcrypt med kostnad 12,
så hver ny app og hver registrering koster tid). Databasefila leses direkte med `sqlite3`
for å vise at innholdet er kryptert.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pytest
from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient

from app.adapters.lagring import Lagring, apne_lagring
from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger, les_innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.main import lag_app
from app.services.analyse import AnalyseService
from app.services.forbedre import ForbedreService
from app.services.historikk import MAKS_NAVN, HistorikkService, trinn2_sitater
from tests.spion import SpionPort, TellendeGrenser

KLIENT = "127.0.0.1"
PASSORD = "hemmelig-passord-42"
KONTO_A = "konto-a"
KONTO_B = "konto-b"


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def okonomi(testsett: Testsett) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == "01-okonomi")


@pytest.fixture(scope="module")
def informatikk(testsett: Testsett) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == "02-informatikk")


# --- Service ---------------------------------------------------------------------------------


class Oppsett:
    """Analysen og forbedringen med demoporten, en spion og en tellende grense."""

    def __init__(self, innstillinger: Innstillinger, testsett: Testsett) -> None:
        self.port = SpionPort(indre=DemoKlient(testsett))
        self.grenser = TellendeGrenser()
        self.analyse = AnalyseService(self.port, self.grenser, innstillinger, PROMPT_VERSJON)
        self.lagring: Lagring = apne_lagring(None, innstillinger.encryption_key, ny_fil=False)
        for konto_id in (KONTO_A, KONTO_B):
            self.lagring.opprett_konto(
                konto_id=konto_id,
                epost=f"{konto_id}@eksempel.no",
                passord_hash="x",
                samtykke_tid="2026-12-03T00:00:00+00:00",
                opprettet="2026-12-03T00:00:00+00:00",
            )
        self.tid = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
        self.service = HistorikkService(self.analyse, self.lagring, klokke=lambda: self.tid)
        self.testsett = testsett

    def analyser(self, par: Testpar):
        resultat = self.analyse.analyser(cv=par.cv, annonse=par.annonse, klient_id=KLIENT)
        # Tellerne gjelder bare lagringen.
        self.port.kall.clear()
        self.grenser.kall.clear()
        return resultat

    def trinn2(self, par: Testpar, resultat, skrivemodus: str = "foresla") -> dict:
        forbedre = ForbedreService(self.analyse, DemoKlient(self.testsett), TellendeGrenser())
        svar = forbedre.forbedre(
            cv=par.cv,
            annonse=par.annonse,
            nokkelord=[n.tekst for n in resultat.nokkelord],
            nokkelord_token=resultat.nokkelord_token,
            skrivemodus=skrivemodus,  # type: ignore[arg-type]
            klient_id=KLIENT,
        )
        return json.loads(json.dumps(asdict(svar)))

    def lagre(self, par: Testpar, resultat, konto_id: str = KONTO_A, **endringer):
        felter = {
            "konto_id": konto_id,
            "navn": resultat.stillingstittel,
            "cv": par.cv,
            "annonse": par.annonse,
            "nokkelord": [n.tekst for n in resultat.nokkelord],
            "nokkelord_token": resultat.nokkelord_token,
        }
        felter.update(endringer)
        return self.service.lagre(**felter)


@pytest.fixture
def oppsett(demo_innstillinger: Innstillinger, testsett: Testsett) -> Oppsett:
    return Oppsett(demo_innstillinger, testsett)


def _feil(funksjon) -> AppFeil:
    with pytest.raises(AppFeil) as info:
        funksjon()
    return info.value


def test_lagre_regner_paa_nytt_uten_spraakmodell_og_lagrer_tjenerens_resultat(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    lagret = oppsett.lagre(okonomi, resultat, navn="  Trainee økonomi  ")

    assert lagret.navn == "Trainee økonomi"
    # Nøkkelordene kommer fra tokenet: ingen kall til porten og ingen grense brukt.
    assert oppsett.port.kall == []
    assert oppsett.grenser.kall == [] and oppsett.grenser.genereringer == []

    rad = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    assert rad is not None
    assert (rad.navn, rad.annonse, rad.score, rad.sprak) == (
        "Trainee økonomi",
        okonomi.annonse,
        resultat.score,
        "nb",
    )
    assert rad.trinn2 is None
    assert rad.opprettet == rad.endret == oppsett.tid.isoformat()
    snapshot = json.loads(rad.resultat)
    forventet = json.loads(json.dumps(asdict(resultat)))
    # Samme analyse som klienten fikk, bortsett fra at nøkkelordene nå er gjenbrukt.
    forventet["nokkelord_gjenbrukt"] = True
    assert snapshot == forventet

    cv = oppsett.lagring.hent_lagret_cv(konto_id=KONTO_A, lagret_cv_id=rad.lagret_cv_id)
    assert cv is not None and (cv.cv, cv.sprak) == (okonomi.cv, "nb")


@pytest.mark.parametrize(
    "endring",
    [
        {"nokkelord_token": "ikke.et-token"},
        {"nokkelord_token": ""},
        # Et nøkkelord som er Ikke funnet fjernet for å heve scoren: tokenet stemmer ikke.
        "fjern_gap",
        # Samme nøkkelord, men en annen annonse.
        "annen_annonse",
    ],
)
def test_ugyldig_token_gir_nokkelord_ugyldig_og_ingenting_lagres(oppsett, okonomi, informatikk, endring):
    resultat = oppsett.analyser(okonomi)
    if endring == "fjern_gap":
        endring = {
            "nokkelord": [n.tekst for n in resultat.nokkelord if n.klassifisering != "ikke_funnet"]
        }
        assert len(endring["nokkelord"]) < len(resultat.nokkelord)
    elif endring == "annen_annonse":
        endring = {"annonse": informatikk.annonse, "cv": informatikk.cv}
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, **endring))
    assert feil.kode == Feilkode.NOKKELORD_UGYLDIG
    assert oppsett.port.kall == [] and oppsett.grenser.kall == []
    assert oppsett.lagring.antall_analyser(konto_id=KONTO_A) == 0
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 0


def test_resultatet_regnes_for_cv_en_som_sendes(oppsett, okonomi):
    """En annen CV mot samme gyldige nøkkelord gir tjenerens score for den CV-en."""
    resultat = oppsett.analyser(okonomi)
    kort_cv = okonomi.cv.split("\n\n")[0] + "\n\n" + " ".join(["Jeg liker å lese bøker."] * 8)
    egen = oppsett.analyse.analyser(
        cv=kort_cv,
        annonse=okonomi.annonse,
        klient_id=KLIENT,
        nokkelord=[n.tekst for n in resultat.nokkelord],
        nokkelord_token=resultat.nokkelord_token,
    )
    lagret = oppsett.lagre(okonomi, resultat, cv=kort_cv)
    rad = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    assert rad is not None and rad.score == egen.score < resultat.score
    assert json.loads(rad.resultat)["cv"] == kort_cv


@pytest.mark.parametrize(
    ("navn", "grunn"),
    [("", "tom"), ("   \n ", "tom"), ("x" * (MAKS_NAVN + 1), "for_langt")],
)
def test_ugyldig_navn(oppsett, okonomi, navn, grunn):
    resultat = oppsett.analyser(okonomi)
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, navn=navn))
    assert (feil.kode, feil.felt, feil.detaljer) == (
        Feilkode.UGYLDIG_FORESPORSEL,
        "navn",
        {"grunn": grunn},
    )
    assert oppsett.lagring.antall_analyser(konto_id=KONTO_A) == 0


def test_navn_paa_120_tegn_etter_trimming_godtas(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    navn = "ø" * MAKS_NAVN
    assert oppsett.lagre(okonomi, resultat, navn=f"  {navn} ").navn == navn


def test_lagret_cv_gjenbrukes_bare_for_egen_konto_og_lik_tekst(oppsett, okonomi, informatikk):
    resultat = oppsett.analyser(okonomi)
    forste = oppsett.lagre(okonomi, resultat)
    cv_id = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=forste.id).lagret_cv_id

    # Samme konto og samme tekst: gjenbrukes.
    andre = oppsett.lagre(okonomi, resultat, lagret_cv_id=cv_id)
    assert oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=andre.id).lagret_cv_id == cv_id
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 1

    # Uten id: ny lagret CV, selv med samme tekst.
    oppsett.lagre(okonomi, resultat)
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 2

    # Annen tekst med samme id: ny lagret CV.
    info = oppsett.analyser(informatikk)
    tredje = oppsett.lagre(informatikk, info, lagret_cv_id=cv_id)
    ny_id = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=tredje.id).lagret_cv_id
    assert ny_id != cv_id
    assert oppsett.lagring.hent_lagret_cv(konto_id=KONTO_A, lagret_cv_id=ny_id).cv == informatikk.cv

    # En annen kontos id gjenbrukes aldri, og CV-en der er uendret.
    b = oppsett.lagre(okonomi, resultat, konto_id=KONTO_B, lagret_cv_id=cv_id)
    b_cv = oppsett.lagring.hent_analyse(konto_id=KONTO_B, analyse_id=b.id).lagret_cv_id
    assert b_cv != cv_id
    assert oppsett.lagring.hent_lagret_cv(konto_id=KONTO_B, lagret_cv_id=cv_id) is None
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_B) == 1

    # En id som ikke finnes: ny lagret CV.
    oppsett.lagre(okonomi, resultat, lagret_cv_id="finnes-ikke")
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 4


def test_oppdater_skriver_over_egen_analyse_og_gjenbruker_cv_en(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    lagret = oppsett.lagre(okonomi, resultat, navn="Første")
    for_rad = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    trinn2 = oppsett.trinn2(okonomi, resultat)

    oppsett.tid = datetime(2026, 12, 4, 8, 30, tzinfo=UTC)
    oppdatert = oppsett.service.oppdater(
        konto_id=KONTO_A,
        analyse_id=lagret.id,
        navn="Andre",
        cv=okonomi.cv,
        annonse=okonomi.annonse,
        nokkelord=[n.tekst for n in resultat.nokkelord],
        nokkelord_token=resultat.nokkelord_token,
        trinn2=trinn2,
    )
    assert (oppdatert.id, oppdatert.navn) == (lagret.id, "Andre")
    rad = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    assert rad.navn == "Andre"
    assert json.loads(rad.trinn2) == trinn2
    assert rad.opprettet == for_rad.opprettet and rad.endret == oppsett.tid.isoformat()
    # Samme CV uten `lagret_cv_id`: analysens egen lagrede CV brukes videre.
    assert rad.lagret_cv_id == for_rad.lagret_cv_id
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 1
    assert oppsett.lagring.antall_analyser(konto_id=KONTO_A) == 1


@pytest.mark.parametrize("analyse_id", ["finnes-ikke", "b"])
def test_oppdater_andres_eller_ukjent_analyse_gir_ikke_funnet(oppsett, okonomi, analyse_id):
    resultat = oppsett.analyser(okonomi)
    b = oppsett.lagre(okonomi, resultat, konto_id=KONTO_B, navn="Bs analyse")
    if analyse_id == "b":
        analyse_id = b.id
    feil = _feil(
        lambda: oppsett.service.oppdater(
            konto_id=KONTO_A,
            analyse_id=analyse_id,
            navn="Kapret",
            cv=okonomi.cv,
            annonse=okonomi.annonse,
            nokkelord=[n.tekst for n in resultat.nokkelord],
            nokkelord_token=resultat.nokkelord_token,
        )
    )
    assert feil.kode == Feilkode.IKKE_FUNNET
    assert oppsett.lagring.hent_analyse(konto_id=KONTO_B, analyse_id=b.id).navn == "Bs analyse"
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 0


@pytest.mark.parametrize("skrivemodus", ["foresla", "skriv_om"])
def test_trinn2_lagres_etter_ny_sitatkontroll(oppsett, okonomi, skrivemodus):
    resultat = oppsett.analyser(okonomi)
    trinn2 = oppsett.trinn2(okonomi, resultat, skrivemodus)
    assert list(trinn2_sitater(trinn2))  # det finnes sitater å kontrollere
    lagret = oppsett.lagre(okonomi, resultat, trinn2=trinn2)
    rad = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=lagret.id)
    assert json.loads(rad.trinn2) == trinn2


@pytest.mark.parametrize("hvor", ["forslag", "brevdisposisjon", "omskrivinger", "brevutkast"])
def test_trinn2_med_sitat_som_ikke_staar_i_cv_en_avvises(oppsett, okonomi, hvor):
    resultat = oppsett.analyser(okonomi)
    skrivemodus = "foresla" if hvor in ("forslag", "brevdisposisjon") else "skriv_om"
    trinn2 = oppsett.trinn2(okonomi, resultat, skrivemodus)
    falskt = {"deler": [{"tekst": "Ledet budsjettarbeidet i ", "uthevet": False}, {"tekst": "SAP", "uthevet": True}]}
    if hvor == "forslag":
        trinn2["forslag"][0]["sitat"] = falskt
    elif hvor == "omskrivinger":
        trinn2["omskrivinger"][0]["sitat"] = falskt
    elif hvor == "brevdisposisjon":
        trinn2["brevdisposisjon"]["relevant_erfaring"][-1]["sitater"].append(falskt)
    else:
        trinn2["brevutkast"]["avsnitt"][-1]["sitater"].append(falskt)
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, trinn2=trinn2))
    assert feil.kode == Feilkode.SITATKONTROLL_FEILET
    assert oppsett.lagring.antall_analyser(konto_id=KONTO_A) == 0


def test_trinn2_sitat_fra_en_annen_cv_avvises(oppsett, okonomi, informatikk):
    """Trinn 2 laget for én CV kan ikke lagres sammen med en annen."""
    resultat = oppsett.analyser(okonomi)
    annet = oppsett.analyser(informatikk)
    trinn2 = oppsett.trinn2(informatikk, annet)
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, trinn2=trinn2))
    assert feil.kode == Feilkode.SITATKONTROLL_FEILET


def test_lagret_cv_id_i_svaret_kan_gjenbrukes(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    forste = oppsett.lagre(okonomi, resultat)
    rad = oppsett.lagring.hent_analyse(konto_id=KONTO_A, analyse_id=forste.id)
    assert forste.lagret_cv_id == rad.lagret_cv_id
    andre = oppsett.lagre(okonomi, resultat, lagret_cv_id=forste.lagret_cv_id)
    assert andre.lagret_cv_id == forste.lagret_cv_id
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 1


def _kort_cv(par: Testpar) -> str:
    return par.cv.split("\n\n")[0] + "\n\n" + " ".join(["Jeg liker å lese bøker."] * 8)


def _oppdater(oppsett, par, resultat, analyse_id, cv, **endringer):
    felter = {
        "konto_id": KONTO_A,
        "analyse_id": analyse_id,
        "navn": "Oppdatert",
        "cv": cv,
        "annonse": par.annonse,
        "nokkelord": [n.tekst for n in resultat.nokkelord],
        "nokkelord_token": resultat.nokkelord_token,
    }
    felter.update(endringer)
    return oppsett.service.oppdater(**felter)


def test_oppdater_med_ny_cv_sletter_den_gamle_naar_ingen_bruker_den(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    lagret = oppsett.lagre(okonomi, resultat)
    gammel = lagret.lagret_cv_id

    oppdatert = _oppdater(oppsett, okonomi, resultat, lagret.id, _kort_cv(okonomi))
    assert oppdatert.lagret_cv_id != gammel
    assert oppsett.lagring.hent_lagret_cv(konto_id=KONTO_A, lagret_cv_id=gammel) is None
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 1


def test_oppdater_med_ny_cv_beholder_den_gamle_naar_en_annen_analyse_bruker_den(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    lagret = oppsett.lagre(okonomi, resultat)
    gammel = lagret.lagret_cv_id
    oppsett.lagre(okonomi, resultat, lagret_cv_id=gammel)

    _oppdater(oppsett, okonomi, resultat, lagret.id, _kort_cv(okonomi))
    assert oppsett.lagring.hent_lagret_cv(konto_id=KONTO_A, lagret_cv_id=gammel) is not None
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 2


def test_oppdater_proever_egen_cv_naar_foreslaatt_id_ikke_passer(oppsett, okonomi, informatikk):
    resultat = oppsett.analyser(okonomi)
    lagret = oppsett.lagre(okonomi, resultat)
    annen = oppsett.lagre(informatikk, oppsett.analyser(informatikk))
    oppdatert = _oppdater(
        oppsett, okonomi, resultat, lagret.id, okonomi.cv, lagret_cv_id=annen.lagret_cv_id
    )
    assert oppdatert.lagret_cv_id == lagret.lagret_cv_id
    assert oppsett.lagring.antall_lagrede_cver(konto_id=KONTO_A) == 2


def test_lagring_for_konto_som_ikke_finnes_gir_ikke_innlogget(oppsett, okonomi):
    """F.eks. kontoen er slettet mellom innloggingssjekken og lagringen."""
    resultat = oppsett.analyser(okonomi)
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, konto_id="slettet-konto"))
    assert feil.kode == Feilkode.IKKE_INNLOGGET


def test_fremmednokler_er_slaatt_paa(oppsett):
    with oppsett.lagring._motor.connect() as tilkobling:
        assert tilkobling.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1


@pytest.mark.parametrize(
    ("navn", "forventet"),
    [("Trainee\nøkonomi", "Trainee økonomi"), (" a \t\r\n  b ", "a b"), ("x\u2003y", "x y")],
)
def test_mellomrom_i_navnet_slaas_sammen(oppsett, okonomi, navn, forventet):
    resultat = oppsett.analyser(okonomi)
    assert oppsett.lagre(okonomi, resultat, navn=navn).navn == forventet


@pytest.mark.parametrize("navn", ["Trainee\x07", "\x00navn", "a\x7fb", "a\ud800b"])
def test_kontrolltegn_i_navnet_avvises(oppsett, okonomi, navn):
    resultat = oppsett.analyser(okonomi)
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, navn=navn))
    assert (feil.kode, feil.felt, feil.detaljer) == (
        Feilkode.UGYLDIG_FORESPORSEL,
        "navn",
        {"grunn": "ugyldig"},
    )


def test_trinn2_paa_annet_spraak_avvises(oppsett, okonomi):
    resultat = oppsett.analyser(okonomi)
    trinn2 = oppsett.trinn2(okonomi, resultat)
    trinn2["sprak"] = "en"
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, trinn2=trinn2))
    assert feil.kode == Feilkode.SITATKONTROLL_FEILET


@pytest.mark.parametrize("felt", ["forslag", "sporsmal"])
def test_trinn2_med_ukjent_nokkelordindeks_avvises(oppsett, okonomi, felt):
    resultat = oppsett.analyser(okonomi)
    trinn2 = oppsett.trinn2(okonomi, resultat)
    assert trinn2[felt]
    trinn2[felt][0]["nokkelord_indeks"] = len(resultat.nokkelord)
    feil = _feil(lambda: oppsett.lagre(okonomi, resultat, trinn2=trinn2))
    assert feil.kode == Feilkode.SITATKONTROLL_FEILET
    assert oppsett.lagring.antall_analyser(konto_id=KONTO_A) == 0


# --- Rutene og databasefila ------------------------------------------------------------------


class Ruter:
    """Én app for modulen, med databasefil i en midlertidig mappe."""

    def __init__(self, fil: Path, innstillinger: Innstillinger) -> None:
        self.fil = fil
        self.innstillinger = innstillinger
        self.app = lag_app(innstillinger, lagring=apne_lagring(fil, innstillinger.encryption_key, ny_fil=True))
        self._teller = 0

    def ny_klient(self, innlogget: bool = True) -> TestClient:
        klient = TestClient(self.app, raise_server_exceptions=False)
        if innlogget:
            self._teller += 1
            epost = f"lagre{self._teller}@eksempel.no"
            assert klient.post("/api/konto", json={"epost": epost, "passord": PASSORD, "samtykke": True}).status_code == 201
            assert klient.post("/api/konto/logg-inn", json={"epost": epost, "passord": PASSORD}).status_code == 200
        return klient


@pytest.fixture(scope="module")
def ruter(tmp_path_factory: pytest.TempPathFactory):
    mappe = tmp_path_factory.mktemp("historikk")
    innstillinger = les_innstillinger(miljo={"DEMO_MODE": "true"}, env_fil=mappe / "finnes-ikke.env")
    ruter = Ruter(mappe / "demo.db", innstillinger)
    yield ruter
    ruter.app.state.lagring.lukk()


@pytest.fixture(scope="module")
def klient_a(ruter: Ruter) -> TestClient:
    return ruter.ny_klient()


@pytest.fixture(scope="module")
def klient_b(ruter: Ruter) -> TestClient:
    return ruter.ny_klient()


def _analyse(klient: TestClient, par: Testpar) -> dict:
    svar = klient.post("/api/analyse", json={"cv": par.cv, "annonse": par.annonse})
    assert svar.status_code == 200
    return svar.json()


def _kropp(par: Testpar, analyse: dict, **endringer) -> dict:
    kropp = {
        "navn": analyse["stillingstittel"],
        "cv": par.cv,
        "annonse": par.annonse,
        "nokkelord": [n["tekst"] for n in analyse["nokkelord"]],
        "nokkelord_token": analyse["nokkelord_token"],
    }
    kropp.update(endringer)
    return kropp


def _feilsvar(svar, status: int, kode: str, felt: str | None = None, detaljer=None) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": felt, "detaljer": detaljer}]}


def test_uten_innlogging_gir_ikke_innlogget(ruter, okonomi):
    utlogget = ruter.ny_klient(innlogget=False)
    analyse = _analyse(utlogget, okonomi)
    _feilsvar(utlogget.post("/api/analyser", json=_kropp(okonomi, analyse)), 401, "IKKE_INNLOGGET")
    _feilsvar(utlogget.put("/api/analyser/x", json=_kropp(okonomi, analyse)), 401, "IKKE_INNLOGGET")


def test_post_og_put_gjennom_appen(klient_a, okonomi, ruter):
    analyse = _analyse(klient_a, okonomi)
    trinn2 = klient_a.post(
        "/api/forbedre",
        json={k: v for k, v in _kropp(okonomi, analyse).items() if k != "navn"} | {"skrivemodus": "skriv_om"},
    ).json()

    svar = klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, navn="Trainee økonomi", trinn2=trinn2))
    assert svar.status_code == 201
    data = svar.json()
    assert set(data) == {"id", "navn", "lagret_cv_id"} and data["navn"] == "Trainee økonomi"

    svar = klient_a.put(
        f"/api/analyser/{data['id']}",
        json=_kropp(okonomi, analyse, navn="Ny\r\ntittel", lagret_cv_id=data["lagret_cv_id"]),
    )
    assert svar.status_code == 200
    assert svar.json() == {"id": data["id"], "navn": "Ny tittel", "lagret_cv_id": data["lagret_cv_id"]}

    # Ny POST i samme økt med lagret_cv_id: samme CV gjenbrukes.
    svar = klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, lagret_cv_id=data["lagret_cv_id"]))
    assert svar.status_code == 201 and svar.json()["lagret_cv_id"] == data["lagret_cv_id"]


def test_score_fra_klienten_avvises(klient_a, okonomi):
    analyse = _analyse(klient_a, okonomi)
    for felt in ({"score": 100}, {"resultat": analyse}, {"klassifisering": ["treff"]}):
        svar = klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, **felt))
        _feilsvar(svar, 400, "UGYLDIG_FORESPORSEL")


def test_rutefeil(klient_a, klient_b, okonomi):
    analyse = _analyse(klient_a, okonomi)
    _feilsvar(
        klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, navn=" ")),
        400,
        "UGYLDIG_FORESPORSEL",
        "navn",
        {"grunn": "tom"},
    )
    _feilsvar(
        klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, nokkelord_token="x.y")),
        400,
        "NOKKELORD_UGYLDIG",
    )
    _feilsvar(
        klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, navn=None)),
        400,
        "UGYLDIG_FORESPORSEL",
        "navn",
    )
    trinn2 = klient_a.post(
        "/api/forbedre",
        json={k: v for k, v in _kropp(okonomi, analyse).items() if k != "navn"} | {"skrivemodus": "foresla"},
    ).json()
    trinn2["forslag"][0]["sitat"] = {"deler": [{"tekst": "Dette står ikke i CV-en.", "uthevet": False}]}
    _feilsvar(
        klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, trinn2=trinn2)),
        502,
        "SITATKONTROLL_FEILET",
    )

    # B kan ikke skrive over As analyse, og svaret er det samme som for en ukjent id.
    a_id = klient_a.post("/api/analyser", json=_kropp(okonomi, analyse, navn="As")).json()["id"]
    _feilsvar(klient_b.put(f"/api/analyser/{a_id}", json=_kropp(okonomi, analyse)), 404, "IKKE_FUNNET")
    _feilsvar(klient_b.put("/api/analyser/finnes-ikke", json=_kropp(okonomi, analyse)), 404, "IKKE_FUNNET")


@pytest.mark.parametrize(
    ("endring", "felt"),
    [
        ({"navn": "x" * 501}, "navn"),
        ({"cv": "x" * 100_001}, "cv"),
        ({"annonse": "x" * 100_001}, "annonse"),
        ({"nokkelord": ["a"] * 16}, None),
        ({"nokkelord": ["x" * 201]}, None),
    ],
)
def test_ytre_grenser_i_skjemaet(klient_a, okonomi, endring, felt):
    kropp = _kropp(okonomi, {"stillingstittel": "T", "nokkelord": [], "nokkelord_token": "t"}, **endring)
    _feilsvar(klient_a.post("/api/analyser", json=kropp), 400, "UGYLDIG_FORESPORSEL", felt)


def _setninger(tekst: str) -> list[str]:
    """Setninger og linjer på minst 20 tegn fra en tekst."""
    biter = [b.strip() for linje in tekst.splitlines() for b in linje.split(". ")]
    return [b for b in biter if len(b) >= 20]


def test_innholdet_er_uleselig_i_databasefila(ruter, okonomi, caplog, capsys):
    """Akseptansekriteriet: ingen setning fra CV-en, annonsen eller resultatet kan leses."""
    caplog.set_level(logging.DEBUG)
    klient = ruter.ny_klient()
    analyse = _analyse(klient, okonomi)
    kropp = {k: v for k, v in _kropp(okonomi, analyse).items() if k != "navn"}
    trinn2 = klient.post("/api/forbedre", json=kropp | {"skrivemodus": "skriv_om"}).json()
    navn = "Trainee økonomi hos Nordvik Handel"
    assert klient.post("/api/analyser", json=_kropp(okonomi, analyse, navn=navn, trinn2=trinn2)).status_code == 201

    with closing(sqlite3.connect(ruter.fil)) as tilkobling:
        kolonner = {
            tabell: [r[1] for r in tilkobling.execute(f"PRAGMA table_info({tabell})")]
            for tabell in ("lagret_cv", "analyse")
        }
        rader = {
            tabell: tilkobling.execute(f"SELECT * FROM {tabell}").fetchall()  # noqa: S608
            for tabell in kolonner
        }
    assert kolonner == {
        "lagret_cv": ["id", "konto_id", "cv_kryptert", "sprak", "opprettet"],
        "analyse": [
            "id",
            "konto_id",
            "lagret_cv_id",
            "navn_kryptert",
            "annonse_kryptert",
            "score_kryptert",
            "resultat_kryptert",
            "trinn2_kryptert",
            "sprak",
            "opprettet",
            "endret",
        ],
    }
    assert rader["lagret_cv"] and rader["analyse"]

    # Alle innholdskolonner er Fernet-tokener med appens nøkkel.
    fernet = Fernet(ruter.innstillinger.encryption_key.encode("ascii"))
    with pytest.raises(InvalidToken):
        Fernet(Fernet.generate_key()).decrypt(rader["lagret_cv"][0][2].encode("ascii"))
    for tabell, tabellrader in rader.items():
        for rad in tabellrader:
            for navn_kolonne, verdi in zip(kolonner[tabell], rad, strict=True):
                if verdi is None:
                    # Bare trinn 2 kan mangle (analyser lagret uten trinn 2).
                    assert navn_kolonne == "trinn2_kryptert"
                elif navn_kolonne.endswith("_kryptert"):
                    fernet.decrypt(verdi.encode("ascii"))

    # Ingen setning fra CV-en, annonsen, navnet eller resultatet står i noen kolonne.
    resultattekster = [analyse["stillingstittel"], navn]
    resultattekster += [n["tekst"] for n in analyse["nokkelord"] if len(n["tekst"]) >= 8]
    resultattekster += [s["tekst"] for a in trinn2["brevutkast"]["avsnitt"] for s in a["setninger"]]
    resultattekster += [o["omskrevet"] for o in trinn2["omskrivinger"]]
    hemmelig = _setninger(okonomi.cv) + _setninger(okonomi.annonse) + resultattekster
    assert len(hemmelig) > 20
    alt = "\n".join(str(v) for tabellrader in rader.values() for rad in tabellrader for v in rad)
    with open(ruter.fil, "rb") as f:
        raatt = f.read().decode("utf-8", errors="ignore")
    for tekst in hemmelig:
        assert tekst not in alt
        assert tekst not in raatt
    # Score og navn er heller ikke lesbare som egne verdier.
    assert str(analyse["score"]) not in [str(v) for rad in rader["analyse"] for v in rad]

    # Ingen persondata i loggen (AD-17).
    logg = caplog.text + capsys.readouterr().err
    for tekst in hemmelig:
        assert tekst not in logg
