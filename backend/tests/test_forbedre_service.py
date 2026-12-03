"""Forbedreservicen (AD-20, AD-10, AD-11, NFR-11) med spion-port og tellende grenser."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pytest

from app.adapters.sprakmodell.demo_klient import DemoKlient
from app.adapters.sprakmodell.port import ForeslaSvar, NokkelordSvar, SkrivOmSvar, Trinn2Svar
from app.adapters.sprakmodell.prompter import PROMPT_VERSJON
from app.adapters.testsett import Testpar, Testsett
from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.core.fingeravtrykk import fingeravtrykk
from app.core.klassifisering import Klassifisering, Klassifisert
from app.services.analyse import AnalyseService
from app.services.forbedre import ForbedreService
from tests.spion import TellendeGrenser

KLIENT = "127.0.0.1"


class Trinn2Spion:
    """Spion-port for trinn 2: registrerer alle kall og hva som ble sendt i dem.

    `generer` kaster først feilene i `feil` (én per kall), og svarer deretter med `svar`,
    eller med den indre porten når `svar` er None."""

    def __init__(
        self,
        *,
        indre: DemoKlient | None = None,
        svar: Trinn2Svar | None = None,
        feil: Sequence[AppFeil | Trinn2Svar] = (),
    ) -> None:
        self.indre = indre
        self.svar = svar
        self.feil = list(feil)
        self.nokkelord_kall: list[tuple[Any, ...]] = []
        self.generer_kall: list[tuple[Any, ...]] = []

    def hent_nokkelord(self, annonse: str) -> NokkelordSvar:
        self.nokkelord_kall.append((annonse,))
        assert self.indre is not None
        return self.indre.hent_nokkelord(annonse)

    def generer(
        self, skrivemodus: Any, cv: str, annonse: str, klassifiserte: Sequence[Klassifisert]
    ) -> Trinn2Svar:
        self.generer_kall.append((skrivemodus, cv, annonse, list(klassifiserte)))
        if self.feil:
            neste = self.feil.pop(0)
            if isinstance(neste, AppFeil):
                raise neste
            return neste
        if self.svar is not None:
            return self.svar
        assert self.indre is not None
        return self.indre.generer(skrivemodus, cv, annonse, klassifiserte)

    def har_svar(self, skrivemodus: Any, annonse: str, cv: str) -> bool:
        return self.indre.har_svar(skrivemodus, annonse, cv) if self.indre else True


@pytest.fixture(scope="module")
def testsett() -> Testsett:
    return Testsett()


@pytest.fixture(scope="module")
def okonomi(testsett: Testsett) -> Testpar:
    return next(p for p in testsett.alle_testpar() if p.id == "01-okonomi")


def _tjenester(
    innstillinger: Innstillinger, port: Trinn2Spion, grenser: TellendeGrenser | None = None
) -> tuple[AnalyseService, ForbedreService, TellendeGrenser]:
    grenser = grenser or TellendeGrenser()
    analyse = AnalyseService(port, grenser, innstillinger, PROMPT_VERSJON)
    return analyse, ForbedreService(analyse, port, grenser), grenser


def _analyse(analyse: AnalyseService, par: Testpar):
    return analyse.analyser(cv=par.cv, annonse=par.annonse, klient_id=KLIENT)


def _forbedre(service: ForbedreService, par: Testpar, nokkelord, token):
    return service.forbedre(
        cv=par.cv,
        annonse=par.annonse,
        nokkelord=nokkelord,
        nokkelord_token=token,
        skrivemodus="foresla",
        klient_id=KLIENT,
    )


def _gyldig_svar(okonomi: Testpar, testsett: Testsett) -> ForeslaSvar:
    svar = DemoKlient(testsett).generer("foresla", okonomi.cv, okonomi.annonse, [])
    assert isinstance(svar, ForeslaSvar)
    return svar


def _med_falskt_sitat(svar: ForeslaSvar) -> ForeslaSvar:
    data = svar.model_dump()
    data["forslag"][0]["sitat"] = "Dette står ikke i CV-en i det hele tatt."
    return ForeslaSvar.model_validate(data)


@pytest.fixture
def oppsett(demo_innstillinger, testsett, okonomi):
    """Analysen er gjort; tellerne nullstilles før generering."""

    def lag(port: Trinn2Spion):
        analyse, service, grenser = _tjenester(demo_innstillinger, port)
        resultat = _analyse(analyse, okonomi)
        grenser.kall.clear()
        port.nokkelord_kall.clear()
        return service, grenser, [n.tekst for n in resultat.nokkelord], resultat.nokkelord_token

    return lag


def test_innspilt_foresla_for_testpar_01(oppsett, testsett, okonomi):
    port = Trinn2Spion(indre=DemoKlient(testsett))
    service, grenser, nokkelord, token = oppsett(port)
    resultat = _forbedre(service, okonomi, nokkelord, token)

    assert resultat.skrivemodus == "foresla" and resultat.sprak == "nb"
    assert 1 <= len(resultat.forslag) <= 8
    assert resultat.brevdisposisjon is not None
    assert len(port.generer_kall) == 1
    assert port.nokkelord_kall == []  # nøkkelordene kommer fra tokenet
    assert grenser.genereringer == [fingeravtrykk("grense", okonomi.annonse, okonomi.cv)]
    assert grenser.kall == [KLIENT]

    # Spørsmål for hvert nøkkelord som er Ikke funnet, og bare dem.
    klassifiserte = port.generer_kall[0][3]
    ikke_funnet = [
        i for i, k in enumerate(klassifiserte) if k.klassifisering == Klassifisering.IKKE_FUNNET
    ]
    assert [s.nokkelord_indeks for s in resultat.sporsmal] == ikke_funnet
    assert all(f.nokkelord_indeks not in ikke_funnet for f in resultat.forslag)


@pytest.mark.parametrize(
    ("nokkelord", "token"),
    [
        (None, None),
        (["regnskap"], None),
        (None, "x.y"),
        (["regnskap"], ""),
        (["regnskap"], "ugyldig"),
    ],
    ids=["ingenting", "uten-token", "uten-nokkelord", "tomt-token", "ugyldig-token"],
)
def test_token_kreves(oppsett, testsett, okonomi, nokkelord, token):
    port = Trinn2Spion(indre=DemoKlient(testsett))
    service, grenser, _, _ = oppsett(port)
    with pytest.raises(AppFeil) as feil:
        _forbedre(service, okonomi, nokkelord, token)
    assert feil.value.kode == Feilkode.NOKKELORD_UGYLDIG
    assert port.generer_kall == [] and port.nokkelord_kall == []
    assert grenser.genereringer == [] and grenser.kall == []


def test_endret_nokkelordliste_gir_nokkelord_ugyldig(oppsett, testsett, okonomi):
    port = Trinn2Spion(indre=DemoKlient(testsett))
    service, _, nokkelord, token = oppsett(port)
    with pytest.raises(AppFeil) as feil:
        _forbedre(service, okonomi, [*nokkelord, "Kubernetes"], token)
    assert feil.value.kode == Feilkode.NOKKELORD_UGYLDIG
    assert port.generer_kall == []


def test_token_for_annen_annonse_avvises(demo_innstillinger, testsett, okonomi):
    port = Trinn2Spion(indre=DemoKlient(testsett))
    analyse, service, _ = _tjenester(demo_innstillinger, port)
    annen = next(p for p in testsett.alle_testpar() if p.id == "05-laerer")
    resultat = _analyse(analyse, annen)
    with pytest.raises(AppFeil) as feil:
        _forbedre(
            service, okonomi, [n.tekst for n in resultat.nokkelord], resultat.nokkelord_token
        )
    assert feil.value.kode == Feilkode.NOKKELORD_UGYLDIG


def test_innholdsgrenser_og_sprak_sjekkes_for_token(oppsett, testsett, okonomi):
    port = Trinn2Spion(indre=DemoKlient(testsett))
    service, _, nokkelord, token = oppsett(port)
    with pytest.raises(AppFeil) as feil:
        service.forbedre(
            cv="",
            annonse=okonomi.annonse,
            nokkelord=nokkelord,
            nokkelord_token=token,
            skrivemodus="foresla",
            klient_id=KLIENT,
        )
    assert (feil.value.kode, feil.value.felt) == (Feilkode.TOM_TEKST, "cv")
    assert port.generer_kall == []


def test_sitatkontroll_feilet_far_nytt_forsok_og_lykkes(oppsett, testsett, okonomi):
    gyldig = _gyldig_svar(okonomi, testsett)
    port = Trinn2Spion(indre=DemoKlient(testsett), svar=gyldig, feil=[_med_falskt_sitat(gyldig)])
    service, grenser, nokkelord, token = oppsett(port)
    resultat = _forbedre(service, okonomi, nokkelord, token)
    assert resultat.forslag
    assert len(port.generer_kall) == 2
    assert len(grenser.genereringer) == 1  # én generering, to kall
    assert grenser.kall == [KLIENT, KLIENT]


def test_sitatkontroll_feilet_to_ganger(oppsett, testsett, okonomi):
    falsk = _med_falskt_sitat(_gyldig_svar(okonomi, testsett))
    port = Trinn2Spion(indre=DemoKlient(testsett), svar=falsk)
    service, grenser, nokkelord, token = oppsett(port)
    with pytest.raises(AppFeil) as feil:
        _forbedre(service, okonomi, nokkelord, token)
    assert feil.value.kode == Feilkode.SITATKONTROLL_FEILET
    assert len(port.generer_kall) == 2
    assert len(grenser.genereringer) == 1 and len(grenser.kall) == 2


@pytest.mark.parametrize(
    ("feil", "forventet"),
    [
        ([Feilkode.UGYLDIG_SVAR, Feilkode.SITATKONTROLL_FEILET], Feilkode.SITATKONTROLL_FEILET),
        ([Feilkode.SITATKONTROLL_FEILET, Feilkode.UGYLDIG_SVAR], Feilkode.UGYLDIG_SVAR),
    ],
)
def test_budsjettet_er_felles_og_siste_feil_returneres(
    oppsett, testsett, okonomi, feil, forventet
):
    port = Trinn2Spion(
        indre=DemoKlient(testsett),
        svar=_gyldig_svar(okonomi, testsett),
        feil=[AppFeil(k) for k in feil],
    )
    service, _, nokkelord, token = oppsett(port)
    with pytest.raises(AppFeil) as info:
        _forbedre(service, okonomi, nokkelord, token)
    assert info.value.kode == forventet
    assert len(port.generer_kall) == 2


def test_ugyldig_svar_far_nytt_forsok(oppsett, testsett, okonomi):
    port = Trinn2Spion(
        indre=DemoKlient(testsett),
        svar=_gyldig_svar(okonomi, testsett),
        feil=[AppFeil(Feilkode.UGYLDIG_SVAR)]
    )
    service, _, nokkelord, token = oppsett(port)
    assert _forbedre(service, okonomi, nokkelord, token).forslag
    assert len(port.generer_kall) == 2


def test_tidsavbrudd_provas_ikke_pa_nytt(oppsett, testsett, okonomi):
    port = Trinn2Spion(
        indre=DemoKlient(testsett),
        svar=_gyldig_svar(okonomi, testsett),
        feil=[AppFeil(Feilkode.TIDSAVBRUDD)]
    )
    service, grenser, nokkelord, token = oppsett(port)
    with pytest.raises(AppFeil) as feil:
        _forbedre(service, okonomi, nokkelord, token)
    assert feil.value.kode == Feilkode.TIDSAVBRUDD
    assert len(port.generer_kall) == 1
    assert len(grenser.genereringer) == 1 and len(grenser.kall) == 1


def test_grense_trinn2_stopper_for_kallet(oppsett, testsett, okonomi):
    class FullGrense(TellendeGrenser):
        def reserver_generering(self, fingeravtrykk: str) -> None:
            raise AppFeil(Feilkode.GRENSE_TRINN2)

    port = Trinn2Spion(indre=DemoKlient(testsett))
    service, _, nokkelord, token = oppsett(port)
    service._grenser = FullGrense()
    with pytest.raises(AppFeil) as feil:
        _forbedre(service, okonomi, nokkelord, token)
    assert feil.value.kode == Feilkode.GRENSE_TRINN2
    assert port.generer_kall == []


def test_cv_sendes_bare_i_generer(demo_innstillinger, testsett, okonomi):
    """NFR-11: CV-en går aldri til `hent_nokkelord`, bare til `generer` i trinn 2."""
    port = Trinn2Spion(indre=DemoKlient(testsett))
    analyse, service, _ = _tjenester(demo_innstillinger, port)
    resultat = _analyse(analyse, okonomi)
    _forbedre(
        service, okonomi, [n.tekst for n in resultat.nokkelord], resultat.nokkelord_token
    )
    assert port.nokkelord_kall == [(okonomi.annonse,)]
    assert all(okonomi.cv not in str(kall) for kall in port.nokkelord_kall)
    (generer,) = port.generer_kall
    assert generer[:3] == ("foresla", okonomi.cv, okonomi.annonse)


# --- Skriv om (story 3.3) ----------------------------------------------------------------


def _skriv_om(service: ForbedreService, par: Testpar, nokkelord, token):
    return service.forbedre(
        cv=par.cv,
        annonse=par.annonse,
        nokkelord=nokkelord,
        nokkelord_token=token,
        skrivemodus="skriv_om",
        klient_id=KLIENT,
    )


def test_skriv_om_forkaster_omskriving_og_markerer_setning_som_nevner_ikke_funnet(
    oppsett, testsett, okonomi
):
    """En omskriving som nevner et nøkkelord som er Ikke funnet, forkastes; en setning i
    brevutkastet som nevner et, beholdes med `markert_nokkelord` (AD-11, FR-14, FR-15)."""
    port = Trinn2Spion(indre=DemoKlient(testsett))
    service, _, nokkelord, token = oppsett(port)
    excel = nokkelord.index("Microsoft Excel")
    sql = nokkelord.index("SQL")
    sitat = "Excel (formler, pivottabeller, diagrammer)"
    port.svar = SkrivOmSvar.model_validate(
        {
            "omskrivinger": [
                {"nokkelord_indeks": excel, "sitat": sitat, "omskrevet": "Microsoft Excel."},
                {"nokkelord_indeks": excel, "sitat": sitat, "omskrevet": "Excel og SQL."},
            ],
            "brevutkast": {
                "avsnitt": [
                    {
                        "setninger": ["Jeg bruker Excel med pivottabeller.", "Jeg kan SQL."],
                        "sitater": [sitat],
                    }
                ]
            },
        }
    )
    resultat = _skriv_om(service, okonomi, nokkelord, token)

    assert resultat.skrivemodus == "skriv_om"
    assert [o.omskrevet for o in resultat.omskrivinger] == ["Microsoft Excel."]
    assert resultat.brevutkast is not None
    (avsnitt,) = resultat.brevutkast.avsnitt
    assert [(s.tekst, s.markert_nokkelord) for s in avsnitt.setninger] == [
        ("Jeg bruker Excel med pivottabeller.", None),
        ("Jeg kan SQL.", nokkelord[sql]),
    ]
    assert resultat.forslag == [] and resultat.brevdisposisjon is None
    assert sql in [s.nokkelord_indeks for s in resultat.sporsmal]
    assert port.generer_kall[0][0] == "skriv_om"


@pytest.mark.parametrize(
    "testpar_id", ["01-okonomi", "02-informatikk", "03-sykepleie", "04-ingenior", "05-laerer"]
)
def test_innspilt_skriv_om_bestar_kontrollen(demo_innstillinger, testsett, testpar_id):
    """Hvert innspilte Skriv om-svar går gjennom `kontroller` i første forsøk."""
    par = next(p for p in testsett.alle_testpar() if p.id == testpar_id)
    port = Trinn2Spion(indre=DemoKlient(testsett))
    analyse, service, _ = _tjenester(demo_innstillinger, port)
    resultat = _analyse(analyse, par)
    ut = _skriv_om(service, par, [n.tekst for n in resultat.nokkelord], resultat.nokkelord_token)
    assert len(port.generer_kall) == 1
    assert ut.omskrivinger and ut.brevutkast is not None and ut.brevutkast.avsnitt
    rad = port.generer_kall[0][3]
    ikke_funnet = {
        i for i, k in enumerate(rad) if k.klassifisering == Klassifisering.IKKE_FUNNET
    }
    assert all(o.nokkelord_indeks not in ikke_funnet for o in ut.omskrivinger)
