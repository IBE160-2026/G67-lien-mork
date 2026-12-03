"""`scripts/spill_inn.py` (AD-8) med en falsk klient og en kopi av testsettet.

Ingen test her gjør nettverkskall eller trenger en ekte nøkkel.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.adapters.sprakmodell.demo_klient import DemoKlient, generer_nokkel, nokkelord_nokkel
from app.adapters.sprakmodell.port import (
    MAKS_NOKKELORD,
    ForeslaSvar,
    NokkelordSvar,
    SkrivOmSvar,
)
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import FERDIGINNSPILT, TESTDATA, Testsett
from app.core.feilkoder import AppFeil, Feilkode
from scripts import spill_inn

NOKKEL = "sk-test-ikke-ekte-HEMMELIG"
TOLV = [f"ord{i}" for i in range(12)]


class FalskKlient:
    def __init__(self, feil: list[AppFeil] | None = None) -> None:
        self.feil = list(feil or [])
        self.kall: list[str] = []

    def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
        self.kall.append(annonse)
        if self.feil:
            raise self.feil.pop(0)
        return NokkelordSvar(stillingstittel=f"Tittel {len(self.kall)}", nokkelord=TOLV)


@pytest.fixture
def kopi(tmp_path: Path) -> Testsett:
    """Testparene uten ferdiginnspilte svar."""
    rot = tmp_path / "testpar"
    for mappe in TESTDATA.iterdir():
        if (mappe / "testpar.json").is_file():
            shutil.copytree(mappe, rot / mappe.name)
    return Testsett(rot)


@pytest.fixture
def miljo() -> dict[str, str]:
    from cryptography.fernet import Fernet

    return {
        "DEMO_MODE": "false",
        "ANTHROPIC_API_KEY": NOKKEL,
        "ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
        "JWT_SECRET": "x" * 40,
    }


def _kjor(argv, miljo, tom_env_fil, testsett, klient, klokke=None):
    tider = iter([0.0, 1.25, 10.0, 12.5, 20.0, 21.0, 30.0, 30.5, 40.0, 42.0, 50.0, 51.0])
    return spill_inn.main(
        argv,
        miljo=miljo,
        env_fil=tom_env_fil,
        testsett=testsett,
        lag_klient=lambda _innstillinger: klient,
        klokke=klokke or (lambda: next(tider)),
    )


def test_spiller_inn_alle_testpar(kopi, miljo, tom_env_fil, capsys):
    klient = FalskKlient()
    assert _kjor([], miljo, tom_env_fil, kopi, klient) == 0

    par = kopi.alle_testpar()
    # Bare annonsen sendes, ett kall per testpar.
    assert klient.kall == [p.annonse for p in par]
    mappe = kopi.rot / FERDIGINNSPILT / PROMPT_VERSJON
    assert {f.name for f in mappe.iterdir()} == {
        f"{nokkelord_nokkel(p.annonse)}.json" for p in par
    }
    for i, p in enumerate(par, start=1):
        data = kopi.les_ferdiginnspilt(PROMPT_VERSJON, nokkelord_nokkel(p.annonse))
        assert data == {"stillingstittel": f"Tittel {i}", "nokkelord": TOLV}
        assert b"\r\n" not in (mappe / f"{nokkelord_nokkel(p.annonse)}.json").read_bytes()

    ut = capsys.readouterr()
    assert "01-okonomi: 12 nøkkelord, 1.2 s" in ut.out
    assert "02-informatikk: 12 nøkkelord, 2.5 s" in ut.out
    assert NOKKEL not in ut.out + ut.err


def test_bare_ett_testpar(kopi, miljo, tom_env_fil, capsys):
    klient = FalskKlient()
    assert _kjor(["--bare", "03-sykepleie"], miljo, tom_env_fil, kopi, klient) == 0
    sykepleie = next(p for p in kopi.alle_testpar() if p.id == "03-sykepleie")
    assert klient.kall == [sykepleie.annonse]
    mappe = kopi.rot / FERDIGINNSPILT / PROMPT_VERSJON
    assert [f.name for f in mappe.iterdir()] == [f"{nokkelord_nokkel(sykepleie.annonse)}.json"]


def test_ukjent_testpar(kopi, miljo, tom_env_fil, capsys):
    klient = FalskKlient()
    assert _kjor(["--bare", "99-finnes-ikke"], miljo, tom_env_fil, kopi, klient) == 2
    assert klient.kall == []


@pytest.mark.parametrize(
    "endring",
    [
        {"ANTHROPIC_API_KEY": ""},
        {"DEMO_MODE": "true"},
        {"DEMO_MODE": "true", "ANTHROPIC_API_KEY": ""},
    ],
)
def test_uten_nokkel_eller_i_demomodus_avsluttes_med_1(
    kopi, miljo, tom_env_fil, capsys, endring
):
    klient = FalskKlient()
    assert _kjor([], {**miljo, **endring}, tom_env_fil, kopi, klient) == 1
    assert klient.kall == []
    assert not (kopi.rot / FERDIGINNSPILT).exists()
    ut = capsys.readouterr()
    assert "ANTHROPIC_API_KEY" in ut.err
    assert NOKKEL not in ut.out + ut.err


def test_ett_nytt_forsok_ved_ugyldig_svar(kopi, miljo, tom_env_fil, capsys):
    klient = FalskKlient(feil=[AppFeil(Feilkode.UGYLDIG_SVAR)])
    assert _kjor(["--bare", "01-okonomi"], miljo, tom_env_fil, kopi, klient) == 0
    assert len(klient.kall) == 2
    assert "2 forsøk" in capsys.readouterr().out


def test_ugyldig_svar_to_ganger_stopper(kopi, miljo, tom_env_fil, capsys):
    klient = FalskKlient(feil=[AppFeil(Feilkode.UGYLDIG_SVAR)] * 2)
    assert _kjor([], miljo, tom_env_fil, kopi, klient) == 1
    assert len(klient.kall) == 2  # stoppet etter første testpar
    assert not (kopi.rot / FERDIGINNSPILT).exists()
    assert "UGYLDIG_SVAR" in capsys.readouterr().err


@pytest.mark.parametrize("kode", [Feilkode.INTERN_FEIL, Feilkode.TIDSAVBRUDD])
def test_avvist_kall_stopper_uten_nytt_forsok(kopi, miljo, tom_env_fil, capsys, kode):
    """Feil nøkkel, kreditt eller forespørsel (INTERN_FEIL) stopper med koden, ikke SDK-tekst."""

    class SdkFeil(Exception):
        status_code = 401

    def kast() -> None:
        try:
            raise SdkFeil(f"hemmelig SDK-tekst {NOKKEL}")
        except SdkFeil:
            raise AppFeil(kode) from None

    class AvvisendeKlient(FalskKlient):
        def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
            self.kall.append(annonse)
            kast()
            raise AssertionError

    klient = AvvisendeKlient()
    assert _kjor([], miljo, tom_env_fil, kopi, klient) == 1
    assert len(klient.kall) == 1
    ut = capsys.readouterr()
    assert str(kode) in ut.err
    assert "SdkFeil, HTTP 401" in ut.err
    assert "hemmelig SDK-tekst" not in ut.out + ut.err
    assert NOKKEL not in ut.out + ut.err


def test_avvist_svar_viser_arsak_antall_og_for_lange_nokkelord(capsys):
    liste = [*TOLV, "a", "b", "Bachelor i økonomi og administrasjon", "x"]
    spill_inn.meld_avvist_svar("for_mange", liste)
    err = capsys.readouterr().err
    assert f"Avvist svar (for_mange): {len(liste)} nøkkelord (høyst {MAKS_NOKKELORD})" in err
    assert "Bachelor i økonomi og administrasjon" in err


def test_avvist_svar_med_tom_tittel_viser_arsaken(capsys):
    spill_inn.meld_avvist_svar("tom_tittel", TOLV)
    err = capsys.readouterr().err
    assert "Avvist svar (tom_tittel)" in err
    assert "for lange: ingen" in err


def test_skrivefeil_gir_klassenavn_og_1(kopi, miljo, tom_env_fil, capsys, monkeypatch):
    def feiler(*args, **kwargs):
        raise PermissionError(f"hemmelig sti {NOKKEL}")

    monkeypatch.setattr(kopi, "skriv_ferdiginnspilt", feiler)
    assert _kjor([], miljo, tom_env_fil, kopi, FalskKlient()) == 1
    ut = capsys.readouterr()
    assert "PermissionError" in ut.err
    assert "hemmelig sti" not in ut.out + ut.err


def test_advarer_om_andre_promptversjoner(kopi, miljo, tom_env_fil, capsys):
    (kopi.rot / FERDIGINNSPILT / "gammel").mkdir(parents=True)
    assert _kjor(["--bare", "01-okonomi"], miljo, tom_env_fil, kopi, FalskKlient()) == 0
    assert "andre promptversjoner (gammel)" in capsys.readouterr().err


def test_ingen_advarsel_uten_andre_versjoner(kopi, miljo, tom_env_fil, capsys):
    assert _kjor(["--bare", "01-okonomi"], miljo, tom_env_fil, kopi, FalskKlient()) == 0
    assert "Advarsel" not in capsys.readouterr().err


def test_ekte_klient_far_meldingen_om_avviste_svar(miljo, tom_env_fil):
    from app.config import les_innstillinger

    port = spill_inn._lag_anthropic_klient(les_innstillinger(miljo=miljo, env_fil=tom_env_fil))
    assert port._ved_avvist_svar is spill_inn.meld_avvist_svar


# --- --trinn2 foresla ----------------------------------------------------------------------


class FalskGenerer:
    """Svarer med det innspilte Foreslå-svaret for testparet; kaster først `feil` / falske svar."""

    def __init__(self, feil: list[AppFeil | str] | None = None) -> None:
        self.feil = list(feil or [])
        self.kall: list[tuple[str, str, str, int]] = []
        self.ekte = DemoKlient(Testsett())

    def generer(self, skrivemodus, cv, annonse, klassifiserte):
        self.kall.append((skrivemodus, cv, annonse, len(klassifiserte)))
        svar = self.ekte.generer(skrivemodus, cv, annonse, klassifiserte)
        if self.feil:
            neste = self.feil.pop(0)
            if isinstance(neste, AppFeil):
                raise neste
            data = svar.model_dump()
            if isinstance(svar, SkrivOmSvar):
                data["omskrivinger"][0]["sitat"] = neste
                return SkrivOmSvar.model_validate(data)
            data["forslag"][0]["sitat"] = neste
            return ForeslaSvar.model_validate(data)
        return svar


@pytest.fixture
def kopi_med_nokkelord(kopi: Testsett) -> Testsett:
    """Testparene med de innspilte nøkkelordsvarene, men uten Foreslå-svar."""
    ekte = Testsett()
    for par in ekte.alle_testpar():
        nokkel = nokkelord_nokkel(par.annonse)
        data = ekte.les_ferdiginnspilt(PROMPT_VERSJON, nokkel)
        assert data is not None
        kopi.skriv_ferdiginnspilt(PROMPT_VERSJON, nokkel, data)
    return kopi


def test_trinn2_spiller_inn_foresla_for_alle_testpar(kopi_med_nokkelord, miljo, tom_env_fil, capsys):
    klient = FalskGenerer()
    assert _kjor(["--trinn2", "foresla"], miljo, tom_env_fil, kopi_med_nokkelord, klient) == 0
    alle = kopi_med_nokkelord.alle_testpar()
    assert [k[0] for k in klient.kall] == ["foresla"] * 5
    assert all(antall >= 10 for *_, antall in klient.kall)  # klassifiserte nøkkelord
    for par in alle:
        data = kopi_med_nokkelord.les_ferdiginnspilt(
            PROMPT_VERSJON, generer_nokkel("foresla", par.annonse, par.cv)
        )
        assert data is not None
        assert ForeslaSvar.model_validate(data) == klient.ekte.generer(
            "foresla", par.cv, par.annonse, []
        )
    ut = capsys.readouterr()
    assert "01-okonomi: " in ut.out and "etter kontrollen" in ut.out and "sitater ordrett" in ut.out
    # Ingen CV-tekst i utskriften.
    for par in alle:
        for linje in (x for x in par.cv.split("\n") if len(x) > 25):
            assert linje not in ut.out + ut.err


def test_trinn2_nytt_forsok_ved_feilet_sitatkontroll(kopi_med_nokkelord, miljo, tom_env_fil, capsys):
    klient = FalskGenerer(feil=["Dette står ikke i CV-en."])
    argv = ["--trinn2", "foresla", "--bare", "01-okonomi"]
    assert _kjor(argv, miljo, tom_env_fil, kopi_med_nokkelord, klient) == 0
    assert len(klient.kall) == 2
    assert "2 forsøk: SITATKONTROLL_FEILET" in capsys.readouterr().out


def test_trinn2_feilet_sitatkontroll_to_ganger_stopper(kopi_med_nokkelord, miljo, tom_env_fil, capsys):
    klient = FalskGenerer(feil=["Finnes ikke.", AppFeil(Feilkode.UGYLDIG_SVAR)])
    assert _kjor(["--trinn2", "foresla"], miljo, tom_env_fil, kopi_med_nokkelord, klient) == 1
    assert len(klient.kall) == 2
    par = kopi_med_nokkelord.alle_testpar()[0]
    assert (
        kopi_med_nokkelord.les_ferdiginnspilt(
            PROMPT_VERSJON, generer_nokkel("foresla", par.annonse, par.cv)
        )
        is None
    )
    err = capsys.readouterr().err
    assert "UGYLDIG_SVAR (SITATKONTROLL_FEILET, UGYLDIG_SVAR)" in err


def test_trinn2_tidsavbrudd_stopper_uten_nytt_forsok(kopi_med_nokkelord, miljo, tom_env_fil, capsys):
    klient = FalskGenerer(feil=[AppFeil(Feilkode.TIDSAVBRUDD)])
    assert _kjor(["--trinn2", "foresla"], miljo, tom_env_fil, kopi_med_nokkelord, klient) == 1
    assert len(klient.kall) == 1
    assert "TIDSAVBRUDD" in capsys.readouterr().err


def test_trinn2_krever_innspilte_nokkelord(kopi, miljo, tom_env_fil, capsys):
    klient = FalskGenerer()
    assert _kjor(["--trinn2", "foresla"], miljo, tom_env_fil, kopi, klient) == 1
    assert klient.kall == []
    assert "BARE_TESTPAR" in capsys.readouterr().err


def test_trinn2_ukjent_skrivemodus_avvises(kopi_med_nokkelord, miljo, tom_env_fil):
    with pytest.raises(SystemExit):
        _kjor(["--trinn2", "tone"], miljo, tom_env_fil, kopi_med_nokkelord, FalskGenerer())


def test_trinn2_feil_i_klassifiseringen_gir_kontrollert_stopp(
    kopi_med_nokkelord, miljo, tom_env_fil, capsys, monkeypatch
):
    from app.services.analyse import AnalyseService

    def feiler(self, **kwargs):
        raise AppFeil(Feilkode.NOKKELORD_UGYLDIG)

    monkeypatch.setattr(AnalyseService, "klassifiser_med_token", feiler)
    klient = FalskGenerer()
    assert _kjor(["--trinn2", "foresla"], miljo, tom_env_fil, kopi_med_nokkelord, klient) == 1
    assert klient.kall == []
    err = capsys.readouterr().err
    assert "analysen feilet med NOKKELORD_UGYLDIG" in err
    assert "Innspillingen er stoppet" in err


# --- --trinn2 skriv_om (story 3.3) ---------------------------------------------------------


def test_trinn2_spiller_inn_skriv_om_for_alle_testpar(
    kopi_med_nokkelord, miljo, tom_env_fil, capsys
):
    klient = FalskGenerer()
    assert _kjor(["--trinn2", "skriv_om"], miljo, tom_env_fil, kopi_med_nokkelord, klient) == 0
    assert [k[0] for k in klient.kall] == ["skriv_om"] * 5
    for par in kopi_med_nokkelord.alle_testpar():
        data = kopi_med_nokkelord.les_ferdiginnspilt(
            PROMPT_VERSJON, generer_nokkel("skriv_om", par.annonse, par.cv)
        )
        assert data is not None
        assert SkrivOmSvar.model_validate(data) == klient.ekte.generer(
            "skriv_om", par.cv, par.annonse, []
        )
        # Foreslå-svaret skrives ikke av en Skriv om-innspilling.
        assert (
            kopi_med_nokkelord.les_ferdiginnspilt(
                PROMPT_VERSJON, generer_nokkel("foresla", par.annonse, par.cv)
            )
            is None
        )
    ut = capsys.readouterr()
    assert "omskrivinger (" in ut.out and "avsnitt" in ut.out
    assert "markerte setninger" in ut.out and "sitater ordrett" in ut.out
    for par in kopi_med_nokkelord.alle_testpar():
        for linje in (x for x in par.cv.split("\n") if len(x) > 25):
            assert linje not in ut.out + ut.err


def test_trinn2_skriv_om_nytt_forsok_ved_feilet_sitatkontroll(
    kopi_med_nokkelord, miljo, tom_env_fil, capsys
):
    klient = FalskGenerer(feil=["Dette står ikke i CV-en."])
    argv = ["--trinn2", "skriv_om", "--bare", "01-okonomi"]
    assert _kjor(argv, miljo, tom_env_fil, kopi_med_nokkelord, klient) == 0
    assert [k[0] for k in klient.kall] == ["skriv_om", "skriv_om"]
    assert "2 forsøk: SITATKONTROLL_FEILET" in capsys.readouterr().out
    par = next(p for p in kopi_med_nokkelord.alle_testpar() if p.id == "01-okonomi")
    data = kopi_med_nokkelord.les_ferdiginnspilt(
        PROMPT_VERSJON, generer_nokkel("skriv_om", par.annonse, par.cv)
    )
    assert data is not None
    assert SkrivOmSvar.model_validate(data) == klient.ekte.generer(
        "skriv_om", par.cv, par.annonse, []
    )
