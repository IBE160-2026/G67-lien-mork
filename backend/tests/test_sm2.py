"""SM-2 (AD-11, FR-14, FR-15): ingen dikting i de ferdiginnspilte svarene for trinn 2.

For alle fem testpar og begge skrivemodusene lastes det innspilte svaret med `DemoKlient`
og kjøres gjennom `kontroller`. Målet er:

- 100 % av sitatene (forslag, omskrivinger, erfaringspunkter og avsnitt) står ordrett i
  CV-en (mellomrom normalisert), og kontrollen består i første forsøk.
- Ingen forbedringsforslag eller omskrevet tekst som vises, nevner et nøkkelord som er
  Ikke funnet etter Treff-regelen (synonymer medregnet).
- Ingen umarkert setning i brevdisposisjonen eller søknadsbrevutkastet nevner et slikt
  nøkkelord, og alle «Bygger på»-sitater i det kontrollerte svaret står ordrett i CV-en.

Ingen nettverkskall: svarene kommer fra `.docs/testdata/` via `adapters/testsett.py`.
"""

from __future__ import annotations

import pytest

from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.port import ForeslaSvar, SkrivOmSvar
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.core.klassifisering import Klassifisering
from app.core.sitatkontroll import nevnte_ikke_funnet, sitat_i_cv
from app.services.analyse import AnalyseService
from app.services.grenser import IngenGrenser
from app.services.trinn2_kontroll import kontroller

IDER = [p.id for p in Testsett().alle_testpar()]
MODUSER = ["foresla", "skriv_om"]


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


def _par(testsett: Testsett, testpar_id: str) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == testpar_id)


def _sitater(svar: ForeslaSvar | SkrivOmSvar) -> list[str]:
    if isinstance(svar, ForeslaSvar):
        return [f.sitat for f in svar.forslag] + [
            s for p in svar.brevdisposisjon.relevant_erfaring for s in p.sitater
        ]
    return [o.sitat for o in svar.omskrivinger] + [
        s for a in svar.brevutkast.avsnitt for s in a.sitater
    ]


def test_det_er_fem_testpar():
    assert len(IDER) == 5
    assert len(set(IDER)) == 5


def test_alle_testpar_har_innspilte_svar_i_begge_moduser(testsett: Testsett):
    klient = DemoKlient(testsett)
    for testpar_id in IDER:
        par = _par(testsett, testpar_id)
        for modus in MODUSER:
            assert klient.har_svar(modus, par.annonse, par.cv), (testpar_id, modus)


@pytest.mark.parametrize("skrivemodus", MODUSER)
@pytest.mark.parametrize("testpar_id", IDER)
def test_sm2_ingen_dikting(demo_innstillinger, testsett: Testsett, testpar_id, skrivemodus):
    par = _par(testsett, testpar_id)
    klient = DemoKlient(testsett)
    analyse = AnalyseService(klient, IngenGrenser(), demo_innstillinger, PROMPT_VERSJON)
    resultat = analyse.analyser(cv=par.cv, annonse=par.annonse, klient_id="sm2")
    sprak, klassifiserte = analyse.klassifiser_med_token(
        cv=par.cv,
        annonse=par.annonse,
        nokkelord=[n.tekst for n in resultat.nokkelord],
        nokkelord_token=resultat.nokkelord_token,
    )
    ikke_funnet = [
        k.tekst for k in klassifiserte if k.klassifisering == Klassifisering.IKKE_FUNNET
    ]

    svar = klient.generer(skrivemodus, par.cv, par.annonse, klassifiserte)

    # 100 % av sitatene i det innspilte svaret står ordrett i CV-en.
    sitater = _sitater(svar)
    assert sitater
    ikke_ordrett = [s for s in sitater if not sitat_i_cv(s, par.cv)]
    assert ikke_ordrett == []

    # Kontrollen består (ellers kaster den SITATKONTROLL_FEILET eller UGYLDIG_SVAR).
    ut = kontroller(svar, par.cv, klassifiserte, sprak, par.annonse)
    assert ut.skrivemodus == skrivemodus

    # Det som vises, nevner aldri et nøkkelord som er Ikke funnet (Treff-regelen).
    if skrivemodus == "foresla":
        tekster = [f.rad for f in ut.forslag]
        assert tekster, "Foreslå skal gi minst ett forslag"
    else:
        tekster = [o.omskrevet for o in ut.omskrivinger]
        assert tekster, "Skriv om skal gi minst én omskrevet tekst"
    for tekst in tekster:
        assert nevnte_ikke_funnet(tekst, ikke_funnet, sprak) == [], tekst

    # Sitatene i svaret som vises, også «Bygger på», er ordrette (segmentene satt sammen).
    vist = [f.sitat for f in ut.forslag] + [o.sitat for o in ut.omskrivinger]
    if ut.brevdisposisjon is not None:
        vist += [s for p in ut.brevdisposisjon.relevant_erfaring for s in p.sitater]
    if ut.brevutkast is not None:
        vist += [s for a in ut.brevutkast.avsnitt for s in a.sitater]
    assert vist
    ikke_ordrett_vist = [s.tekst for s in vist if not sitat_i_cv(s.tekst, par.cv)]
    assert ikke_ordrett_vist == []

    # Brevet: en setning som nevner et nøkkelord som er Ikke funnet, er alltid markert.
    brevsetninger = []
    if ut.brevdisposisjon is not None:
        d = ut.brevdisposisjon
        brevsetninger += d.innledning + d.motivasjon + d.avslutning
        brevsetninger += [s for p in d.relevant_erfaring for s in p.setninger]
    if ut.brevutkast is not None:
        brevsetninger += [s for a in ut.brevutkast.avsnitt for s in a.setninger]
    assert brevsetninger
    for setning in brevsetninger:
        nevnte = nevnte_ikke_funnet(setning.tekst, ikke_funnet, sprak)
        if setning.markert_nokkelord is None:
            assert nevnte == [], setning.tekst
        else:
            assert setning.markert_nokkelord in nevnte, setning.tekst
