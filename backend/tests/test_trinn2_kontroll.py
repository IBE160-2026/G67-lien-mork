"""`services/trinn2_kontroll.kontroller` (AD-11) med testpar 01 (økonomi, norsk) og
testpar 02 (informatikk, engelsk)."""

import pytest

from app.adapters.sprakmodell.port import (
    Avsnitt,
    Brevdisposisjon,
    Brevutkast,
    Erfaringspunkt,
    ForeslaSvar,
    Forslag,
    Omskriving,
    SkrivOmSvar,
)
from app.adapters.testsett import Testpar, Testsett
from app.api.skjema import ForbedreSvar
from app.core.feilkoder import AppFeil, Feilkode
from app.core.klassifisering import Del, Klassifisering, Klassifisert, klassifiser_alle
from app.services.forsok import kall_med_budsjett
from app.services.trinn2_kontroll import kontroller

SITAT_KUNDESERVICE = "Daglig kundeservice og oppfølging av reklamasjoner"
SITAT_EXCEL = "Excel (formler, pivottabeller, diagrammer)"
GALT_SITAT = "Daglig kundeservice og oppfølging av klager"


def _par(nr: int) -> Testpar:
    return Testsett().alle_testpar()[nr]


def _klassifiser(par: Testpar) -> list[Klassifisert]:
    # Nøkkelordene fra fasiten, med stor forbokstav slik de innspilte svarene har dem.
    fasit = Testsett().les_fasit(par.id)
    nokkelord = [n[:1].upper() + n[1:] for n, _ in fasit.forventet]
    return klassifiser_alle(nokkelord, par.cv, par.sprak)


@pytest.fixture(scope="module")
def par() -> Testpar:
    return _par(0)


@pytest.fixture(scope="module")
def klassifiserte(par: Testpar) -> list[Klassifisert]:
    return _klassifiser(par)


def _indeks(klassifiserte: list[Klassifisert], tekst: str) -> int:
    return next(i for i, k in enumerate(klassifiserte) if k.tekst.casefold() == tekst.casefold())


def _ikke_funnet(klassifiserte: list[Klassifisert]) -> list[int]:
    return [
        i for i, k in enumerate(klassifiserte) if k.klassifisering == Klassifisering.IKKE_FUNNET
    ]


def _disposisjon(**endringer) -> Brevdisposisjon:
    felt = {
        "innledning": ["Jeg søker stillingen som økonomikonsulent."],
        "motivasjon": ["Jeg vil jobbe med økonomistyring."],
        "relevant_erfaring": [
            Erfaringspunkt(tekst="Kundeservice fra butikk", sitater=[SITAT_KUNDESERVICE])
        ],
        "avslutning": ["Jeg ser fram til å høre fra dere."],
    }
    felt.update(endringer)
    return Brevdisposisjon(**felt)


def _brevutkast(*avsnitt: Avsnitt) -> Brevutkast:
    return Brevutkast(
        avsnitt=list(avsnitt)
        or [
            Avsnitt(
                setninger=["Jeg har god erfaring med kundeservice.", "Jeg kan Excel."],
                sitater=[SITAT_KUNDESERVICE, SITAT_EXCEL],
            )
        ]
    )


def test_klassifiseringen_er_som_i_fasiten(klassifiserte):
    assert klassifiserte[_indeks(klassifiserte, "Microsoft Excel")].klassifisering == (
        Klassifisering.DELVIS_TREFF
    )
    assert len(_ikke_funnet(klassifiserte)) == 5


def test_foresla_gyldig_svar(par, klassifiserte):
    kundeservice = _indeks(klassifiserte, "kundeservice")
    excel = _indeks(klassifiserte, "Microsoft Excel")
    svar = ForeslaSvar(
        forslag=[
            Forslag(nokkelord_indeks=kundeservice, sitat=SITAT_KUNDESERVICE, rad="Løft fram."),
            Forslag(nokkelord_indeks=excel, sitat=SITAT_EXCEL, rad="Skriv Microsoft Excel."),
        ],
        brevdisposisjon=_disposisjon(),
    )

    resultat = kontroller(svar, par.cv, klassifiserte, "nb")

    assert resultat.skrivemodus == "foresla"
    assert [f.nokkelord_indeks for f in resultat.forslag] == [kundeservice, excel]
    assert resultat.forslag[0].sitat.deler == [
        Del("Daglig ", False),
        Del("kundeservice", True),
        Del(" og oppfølging av reklamasjoner", False),
    ]
    # Delvis treff: synonymet slik det står i CV-en uthves.
    assert resultat.forslag[1].sitat.deler[0] == Del("Excel", True)
    assert resultat.omskrivinger == [] and resultat.brevutkast is None
    disposisjon = resultat.brevdisposisjon
    assert disposisjon is not None
    assert disposisjon.motivasjon[0].markert_nokkelord == "Økonomistyring"
    assert disposisjon.innledning[0].markert_nokkelord is None
    assert [s.nokkelord_indeks for s in resultat.sporsmal] == _ikke_funnet(klassifiserte)

    api = ForbedreSvar.model_validate(resultat)
    assert api.sporsmal[0].type == "sporsmal"
    assert api.forslag[0].sitat.deler[1].uthevet is True


def test_brevdisposisjon_deles_i_setninger_og_markeres(par, klassifiserte):
    punkt = Erfaringspunkt(
        tekst="Kundeservice fra butikk. Brukte SQL til rapporter.", sitater=[SITAT_KUNDESERVICE]
    )
    svar = ForeslaSvar(
        forslag=[],
        brevdisposisjon=_disposisjon(
            motivasjon=["Jeg liker tall. Jeg vil lære fakturering."], relevant_erfaring=[punkt]
        ),
    )
    disposisjon = kontroller(svar, par.cv, klassifiserte, "nb").brevdisposisjon
    assert disposisjon is not None
    assert [(s.tekst, s.markert_nokkelord) for s in disposisjon.motivasjon] == [
        ("Jeg liker tall.", None),
        ("Jeg vil lære fakturering.", "Fakturering"),
    ]
    erfaring = disposisjon.relevant_erfaring[0]
    assert [(s.tekst, s.markert_nokkelord) for s in erfaring.setninger] == [
        ("Kundeservice fra butikk.", None),
        ("Brukte SQL til rapporter.", "SQL"),
    ]


def test_ordrett_sitat_med_annet_mellomrom_bestar(par, klassifiserte):
    svar = ForeslaSvar(
        forslag=[
            Forslag(
                nokkelord_indeks=_indeks(klassifiserte, "kundeservice"),
                sitat="Daglig  kundeservice og\noppfølging   av reklamasjoner",
                rad="Løft fram.",
            )
        ],
        brevdisposisjon=_disposisjon(),
    )
    resultat = kontroller(svar, par.cv, klassifiserte, "nb")
    assert resultat.forslag[0].sitat.deler[-1].tekst == " og oppfølging av reklamasjoner"


def test_forslag_som_nevner_ikke_funnet_forkastes(par, klassifiserte):
    svar = ForeslaSvar(
        forslag=[
            Forslag(
                nokkelord_indeks=_indeks(klassifiserte, "dataanalyse"),
                sitat="Dataanalyse av utvalgsdata i seminaroppgaver",
                rad="Nevn erfaring med Power BI",
            ),
            Forslag(
                nokkelord_indeks=_indeks(klassifiserte, "dataanalyse"),
                sitat="Dataanalyse av utvalgsdata i seminaroppgaver",
                rad="Skriv hvilke verktøy du brukte.",
            ),
        ],
        brevdisposisjon=_disposisjon(),
    )
    resultat = kontroller(svar, par.cv, klassifiserte, "nb")
    assert [f.rad for f in resultat.forslag] == ["Skriv hvilke verktøy du brukte."]


@pytest.mark.parametrize("indeks", ["SQL", 99])
def test_forslag_paa_ikke_funnet_eller_ugyldig_indeks_forkastes(par, klassifiserte, indeks):
    if isinstance(indeks, str):
        indeks = _indeks(klassifiserte, indeks)
    svar = ForeslaSvar(
        forslag=[Forslag(nokkelord_indeks=indeks, sitat=SITAT_KUNDESERVICE, rad="Råd.")],
        brevdisposisjon=_disposisjon(),
    )
    assert kontroller(svar, par.cv, klassifiserte, "nb").forslag == []


@pytest.mark.parametrize("indeks", ["Power BI", 99])
def test_omskriving_paa_ikke_funnet_eller_ugyldig_indeks_forkastes(par, klassifiserte, indeks):
    if isinstance(indeks, str):
        indeks = _indeks(klassifiserte, indeks)
    svar = SkrivOmSvar(
        omskrivinger=[
            Omskriving(nokkelord_indeks=indeks, sitat=SITAT_KUNDESERVICE, omskrevet="Kundeservice")
        ],
        brevutkast=_brevutkast(),
    )
    assert kontroller(svar, par.cv, klassifiserte, "nb").omskrivinger == []


def test_omskriving_med_delvis_treff_eksakt_form_beholdes(par, klassifiserte):
    excel = _indeks(klassifiserte, "Microsoft Excel")
    svar = SkrivOmSvar(
        omskrivinger=[
            Omskriving(
                nokkelord_indeks=excel,
                sitat=SITAT_EXCEL,
                omskrevet="Microsoft Excel (formler, pivottabeller, diagrammer)",
            ),
            Omskriving(
                nokkelord_indeks=_indeks(klassifiserte, "regnskap"),
                sitat="Relevante emner: bedriftsøkonomi, grunnleggende regnskap",
                omskrevet="Regnskap og budsjettering",
            ),
        ],
        brevutkast=_brevutkast(),
    )
    resultat = kontroller(svar, par.cv, klassifiserte, "nb")
    assert resultat.skrivemodus == "skriv_om"
    assert [o.nokkelord_indeks for o in resultat.omskrivinger] == [excel]
    assert resultat.forslag == [] and resultat.brevdisposisjon is None


def test_brevsetning_som_nevner_ikke_funnet_markeres_og_beholdes(par, klassifiserte):
    svar = SkrivOmSvar(
        omskrivinger=[],
        brevutkast=_brevutkast(
            Avsnitt(
                setninger=[
                    "Jeg har god erfaring med kundeservice.",
                    "Jeg har brukt SQL i flere prosjekter. Jeg liker Excel.",
                ],
                sitater=[SITAT_KUNDESERVICE],
            )
        ),
    )
    resultat = kontroller(svar, par.cv, klassifiserte, "nb")
    assert resultat.brevutkast is not None
    setninger = resultat.brevutkast.avsnitt[0].setninger
    assert [(s.tekst, s.markert_nokkelord) for s in setninger] == [
        ("Jeg har god erfaring med kundeservice.", None),
        ("Jeg har brukt SQL i flere prosjekter.", "SQL"),
        ("Jeg liker Excel.", None),
    ]
    sitat = resultat.brevutkast.avsnitt[0].sitater[0]
    assert Del("kundeservice", True) in sitat.deler
    assert ForbedreSvar.model_validate(resultat).brevutkast is not None


def test_avsnitt_uten_setninger_gir_ugyldig_svar(par, klassifiserte):
    # Porten avviser blanke setninger; her omgås valideringen for å teste vernet i servicen.
    avsnitt = Avsnitt.model_construct(setninger=["  "], sitater=[SITAT_KUNDESERVICE])
    svar = SkrivOmSvar(omskrivinger=[], brevutkast=Brevutkast.model_construct(avsnitt=[avsnitt]))
    with pytest.raises(AppFeil) as feil:
        kontroller(svar, par.cv, klassifiserte, "nb")
    assert feil.value.kode == Feilkode.UGYLDIG_SVAR


def test_engelsk_testpar_skriv_om():
    par = _par(1)
    klassifiserte = _klassifiser(par)
    javascript = _indeks(klassifiserte, "JavaScript")
    react = _indeks(klassifiserte, "React")
    svar = SkrivOmSvar(
        omskrivinger=[
            Omskriving(
                nokkelord_indeks=javascript,
                sitat="Python, JS, HTML, CSS",
                omskrevet="Python, JavaScript, HTML, CSS",
            ),
            Omskriving(
                nokkelord_indeks=react,
                sitat="Built the front end with React and a small Node.js backend",
                omskrevet="Built the front end with React and TypeScript",
            ),
        ],
        brevutkast=_brevutkast(
            Avsnitt(
                setninger=["I use Git daily. I have shipped Docker images."],
                sitater=["Used Git and pull requests in a team of five"],
            )
        ),
    )
    resultat = kontroller(svar, par.cv, klassifiserte, "en")
    assert [o.nokkelord_indeks for o in resultat.omskrivinger] == [javascript]
    assert Del("JS", True) in resultat.omskrivinger[0].sitat.deler
    assert resultat.brevutkast is not None
    assert [s.markert_nokkelord for s in resultat.brevutkast.avsnitt[0].setninger] == [
        None,
        "Docker",
    ]
    assert [s.nokkelord_indeks for s in resultat.sporsmal] == _ikke_funnet(klassifiserte)
    assert ForbedreSvar.model_validate(resultat).sprak == "en"


def _feil_i(sted: str, klassifiserte: list[Klassifisert]) -> ForeslaSvar | SkrivOmSvar:
    kundeservice = _indeks(klassifiserte, "kundeservice")
    if sted == "forslag":
        return ForeslaSvar(
            forslag=[Forslag(nokkelord_indeks=kundeservice, sitat=GALT_SITAT, rad="Råd.")],
            brevdisposisjon=_disposisjon(),
        )
    if sted == "erfaringspunkt":
        punkt = Erfaringspunkt(tekst="t", sitater=[SITAT_KUNDESERVICE, GALT_SITAT])
        return ForeslaSvar(forslag=[], brevdisposisjon=_disposisjon(relevant_erfaring=[punkt]))
    if sted == "omskriving":
        return SkrivOmSvar(
            omskrivinger=[
                Omskriving(nokkelord_indeks=kundeservice, sitat=GALT_SITAT, omskrevet="x")
            ],
            brevutkast=_brevutkast(),
        )
    if sted == "avsnitt":
        return SkrivOmSvar(
            omskrivinger=[],
            brevutkast=_brevutkast(Avsnitt(setninger=["s."], sitater=[GALT_SITAT])),
        )
    # Oppdiktet sitat, også når forslaget ellers ville blitt forkastet (Ikke funnet-indeks).
    return ForeslaSvar(
        forslag=[
            Forslag(
                nokkelord_indeks=_indeks(klassifiserte, "SQL"), sitat="Fem år med SQL", rad="Råd."
            )
        ],
        brevdisposisjon=_disposisjon(),
    )


@pytest.mark.parametrize(
    "sted", ["forslag", "erfaringspunkt", "omskriving", "avsnitt", "oppdiktet"]
)
def test_feilet_sitat_gir_sitatkontroll_feilet(par, klassifiserte, sted):
    with pytest.raises(AppFeil) as feil:
        kontroller(_feil_i(sted, klassifiserte), par.cv, klassifiserte, "nb")
    assert feil.value.kode == Feilkode.SITATKONTROLL_FEILET


def test_feilet_sitatkontroll_proves_paa_nytt(par, klassifiserte):
    svar = [
        _feil_i("forslag", klassifiserte),
        ForeslaSvar(forslag=[], brevdisposisjon=_disposisjon()),
    ]
    kall = []

    def forsok():
        kall.append(1)
        return kontroller(svar[len(kall) - 1], par.cv, klassifiserte, "nb")

    assert kall_med_budsjett(forsok).skrivemodus == "foresla"
    assert len(kall) == 2


def test_to_feilede_sitatkontroller_gir_sitatkontroll_feilet(par, klassifiserte):
    kall = []

    def forsok():
        kall.append(1)
        return kontroller(_feil_i("avsnitt", klassifiserte), par.cv, klassifiserte, "nb")

    with pytest.raises(AppFeil) as feil:
        kall_med_budsjett(forsok)
    assert feil.value.kode == Feilkode.SITATKONTROLL_FEILET
    assert len(kall) == 2


# --- Regler for omskrivinger (story 3.3) --------------------------------------------------


def _omskrevet(par, klassifiserte, *par_sitat_tekst, annonse: str = "") -> list[str]:
    kundeservice = _indeks(klassifiserte, "kundeservice")
    svar = SkrivOmSvar(
        omskrivinger=[
            Omskriving(nokkelord_indeks=kundeservice, sitat=sitat, omskrevet=tekst)
            for sitat, tekst in par_sitat_tekst
        ],
        brevutkast=_brevutkast(),
    )
    return [o.omskrevet for o in kontroller(svar, par.cv, klassifiserte, "nb", annonse).omskrivinger]


@pytest.mark.parametrize(
    "tekst",
    [
        SITAT_KUNDESERVICE,
        SITAT_KUNDESERVICE + ".",
        "  Daglig kundeservice\nog oppfølging av   reklamasjoner . ",
    ],
    ids=["lik", "med-punktum", "annet-mellomrom"],
)
def test_omskriving_lik_sitatet_forkastes(par, klassifiserte, tekst):
    assert _omskrevet(par, klassifiserte, (SITAT_KUNDESERVICE, tekst)) == []


def test_omskriving_med_endret_tekst_beholdes(par, klassifiserte):
    tekst = "Kundeservice i daglig drift, med oppfølging av reklamasjoner."
    assert _omskrevet(par, klassifiserte, (SITAT_KUNDESERVICE, tekst)) == [tekst]


def test_samme_sitat_skrevet_om_igjen_forkastes_forste_beholdes(par, klassifiserte):
    forste = "Kundeservice i daglig drift."
    andre = "Oppfølging av reklamasjoner og kundeservice."
    annet_sitat = " Daglig  kundeservice og oppfølging av reklamasjoner"  # samme etter normalisering
    assert _omskrevet(
        par, klassifiserte, (SITAT_KUNDESERVICE, forste), (annet_sitat, andre)
    ) == [forste]


def test_omskriving_lik_sitatet_sperrer_ikke_en_senere_omskriving(par, klassifiserte):
    tekst = "Kundeservice i daglig drift."
    assert _omskrevet(
        par, klassifiserte, (SITAT_KUNDESERVICE, SITAT_KUNDESERVICE), (SITAT_KUNDESERVICE, tekst)
    ) == [tekst]


@pytest.mark.parametrize(
    ("tekst", "annonse", "beholdes"),
    [
        ("Kundeservice for 250 kunder hver dag.", "", False),
        ("Kundeservice siden 2023, med reklamasjoner.", "", True),
        ("Kundeservice i 777 butikker.", "", False),
        ("Kundeservice i 777 butikker.", "Vi har 777 butikker.", True),
        ("Kundeservice for 2023 og 250 kunder.", "", False),
    ],
    ids=["ukjent-tall", "tall-i-cv", "tall-bare-i-annonsen-uten-annonse", "tall-i-annonsen",
         "ett-ukjent-av-to"],
)
def test_omskriving_med_tall_som_ikke_star_i_cv_eller_annonse_forkastes(
    par, klassifiserte, tekst, annonse, beholdes
):
    ut = _omskrevet(par, klassifiserte, (SITAT_KUNDESERVICE, tekst), annonse=annonse)
    assert ut == ([tekst] if beholdes else [])
