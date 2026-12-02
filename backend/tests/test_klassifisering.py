"""Klassifisering, sitat, samme nøkkelord og duplikater (FR-5, FR-7, AD-5)."""

import pytest

from app.core.klassifisering import (
    Del,
    Klassifisering,
    Sitat,
    fjern_duplikater,
    finn_sitat,
    klassifiser,
    klassifiser_alle,
    samme_nokkelord,
)

T, D, I = Klassifisering.TREFF, Klassifisering.DELVIS_TREFF, Klassifisering.IKKE_FUNNET


@pytest.mark.parametrize(
    ("nokkelord", "cv", "sprak", "forventet", "synonym"),
    [
        # FR-5-tabellen
        ("prosjekt", "Jeg ledet prosjektet", "nb", T, None),
        ("prosjektledelse", "Jeg var prosjektlederen", "nb", I, None),
        ("R", "Power BI, Excel", "en", I, None),
        ("R", "analyse i R og Python", "nb", T, None),
        ("R", "analysis in R and Python", "en", T, None),
        ("SQL", "Erfaring med sql-databaser", "nb", T, None),
        ("matematikk", "matematikkdidaktikk", "nb", T, None),
        ("pårørende", "pårørendesamtaler", "nb", T, None),
        ("design", "redesign", "en", I, None),
        ("Excel", "EXCEL", "nb", T, None),
        ("Microsoft Excel", "Excel", "nb", D, "Excel"),
        ("JavaScript", "JS", "en", D, "JS"),
        # Øvrige rader i matrisen
        ("REST API", "Built REST APIs", "en", T, None),
        ("økonomistyring", "økonomi", "nb", I, None),
        ("PostgreSQL", "MySQL", "en", I, None),
        ("HLR", "Kurs i hjerte-lungeredning", "nb", D, "hjerte-lungeredning"),
    ],
)
def test_klassifisering(nokkelord, cv, sprak, forventet, synonym):
    resultat = klassifiser(nokkelord, cv, sprak)
    assert resultat.klassifisering == forventet
    assert resultat.synonym == synonym
    assert resultat.tekst == nokkelord
    if forventet == I:
        assert resultat.sitat is None
    else:
        assert resultat.sitat is not None
        assert any(d.uthevet for d in resultat.sitat.deler)


def test_microsoft_excel_pa_engelsk_er_ikke_i_listen():
    assert klassifiser("Microsoft Excel", "Excel", "en").klassifisering == I


def test_sammensatt_siste_del_med_endelse():
    assert klassifiser("matematikk", "realfagsmatematikken", "nb").klassifisering == T


def test_engelsk_bare_hele_ord_med_endelse():
    assert klassifiser("database", "databases", "en").klassifisering == T
    assert klassifiser("database", "databaseadmin", "en").klassifisering == I


def test_kort_norsk_nokkelord_bare_hele_ord():
    assert klassifiser("sql", "mysqlbase", "nb").klassifisering == I


def test_endelse_bare_pa_siste_ord():
    assert klassifiser("REST API", "RESTs API", "en").klassifisering == I


def test_treff_gar_foran_synonym():
    resultat = klassifiser("Microsoft Excel", "Microsoft Excel og Excel", "nb")
    assert resultat.klassifisering == T
    assert resultat.synonym is None


def test_sitat_listelinje():
    cv = "Erfaring\n- Excel og SQL-rapporter\nMer tekst."
    sitat = klassifiser("Excel", cv, "nb").sitat
    assert sitat == Sitat([Del("Excel", True), Del(" og SQL-rapporter", False)])
    assert sitat.tekst == "Excel og SQL-rapporter"


@pytest.mark.parametrize(
    ("linje", "forventet"),
    [
        ("* Excel. Mye. Mer", "Excel. Mye. Mer"),
        ("• Excel. A", "Excel. A"),
        ("| Excel. | x |", "Excel. | x |"),
        ("1. Excel. B", "Excel. B"),
        ("2) Excel. C", "Excel. C"),
        ("  -   Bruker Excel daglig", "Bruker Excel daglig"),
    ],
)
def test_sitat_hele_listelinjen_uten_listemerket(linje, forventet):
    tekst = "Topp\n" + linje + "\nBunn"
    sitat = finn_sitat("Excel", tekst, "nb")
    assert sitat.tekst == forventet
    assert sitat.tekst in tekst


@pytest.mark.parametrize("ord", ["Node.js", "ASP.NET", "f.eks", "3.5"])
def test_punktum_mellom_tegn_holder_ordet_samlet(ord):
    assert klassifiser(ord, f"Brukte {ord} mye.", "en").klassifisering == T


def test_punktum_til_slutt_er_ikke_del_av_ordet():
    assert klassifiser("SQL", "Jeg kan SQL.", "nb").klassifisering == T
    assert finn_sitat("SQL", "Jeg kan SQL. Og mer.", "nb").tekst == "Jeg kan SQL."


def test_js_i_node_js_er_ikke_funnet():
    assert klassifiser("JS", "Built a small Node.js backend", "en").klassifisering == I
    assert klassifiser("JavaScript", "Built a small Node.js backend", "en").klassifisering == I


def test_javascript_siterer_js_linjen_ikke_node_js():
    cv = (
        "Projects\n"
        "- Built the front end with React and a small Node.js backend\n"
        "Skills\n"
        "- Python, JS, HTML, CSS\n"
    )
    resultat = klassifiser("JavaScript", cv, "en")
    assert resultat.klassifisering == D
    assert resultat.synonym == "JS"
    assert resultat.sitat == Sitat([Del("Python, ", False), Del("JS", True), Del(", HTML, CSS", False)])


def test_skilletegnet_i_nokkelordet_er_tillatt_mellom_ordene():
    sitat = finn_sitat("CI/CD", "- Help maintain our CI/CD pipelines", "en")
    assert sitat is not None
    assert [d.tekst for d in sitat.deler if d.uthevet] == ["CI/CD"]
    assert klassifiser("CI/CD", "Set up CI/CD pipelines.", "en").klassifisering == T
    assert klassifiser("REST API", "Built a REST/API layer.", "en").klassifisering == I


def test_sitat_setning():
    cv = "Jeg liker tall. Jeg ledet prosjektet i 2024. Ferdig."
    sitat = klassifiser("prosjekt", cv, "nb").sitat
    assert sitat == Sitat(
        [Del("Jeg ledet ", False), Del("prosjektet", True), Del(" i 2024.", False)]
    )


def test_sitat_setning_uten_punktum_slutter_ved_linjeslutt():
    cv = "Første linje.\nJeg kan SQL og Python\nSiste."
    assert finn_sitat("SQL", cv, "nb").tekst == "Jeg kan SQL og Python"


def test_sitat_forste_forekomst_og_hele_sammensatte_ordet_uthevet():
    cv = "Jeg underviste i matematikkdidaktikk. Matematikk er gøy."
    sitat = finn_sitat("matematikk", cv, "nb")
    assert sitat.tekst == "Jeg underviste i matematikkdidaktikk."
    assert [d.tekst for d in sitat.deler if d.uthevet] == ["matematikkdidaktikk"]


def test_sitat_delvis_treff_uthever_synonymet():
    sitat = klassifiser("HLR", "Jeg har kurs i hjerte-lungeredning.", "nb").sitat
    assert [d.tekst for d in sitat.deler if d.uthevet] == ["hjerte-lungeredning"]


def test_annonse_sitat():
    annonse = "Vi søker deg. Du kan Excel godt! Søk nå."
    assert finn_sitat("Excel", annonse, "nb").tekst == "Du kan Excel godt!"
    assert finn_sitat("Python", annonse, "nb") is None


@pytest.mark.parametrize(("a", "b"), [("SQL", "sql"), ("prosjekter", "prosjekt")])
def test_samme_nokkelord(a, b):
    assert samme_nokkelord(a, b, "nb", False)
    assert samme_nokkelord(b, a, "nb", False)


def test_samme_nokkelord_med_synonymer():
    assert not samme_nokkelord("JS", "JavaScript", "en", False)
    assert not samme_nokkelord("JavaScript", "JS", "en", False)
    assert samme_nokkelord("JS", "JavaScript", "en", True)
    assert samme_nokkelord("JavaScript", "JS", "en", True)


def test_samme_nokkelord_uten_sammensetningsregel():
    assert not samme_nokkelord("matematikk", "matematikkdidaktikk", "nb", False)
    assert not samme_nokkelord("SQL", "PostgreSQL", "en", True)


def test_fjern_duplikater():
    assert fjern_duplikater(["Excel", "excel", "SQL"], "nb") == ["Excel", "SQL"]
    assert fjern_duplikater(["prosjekt", "SQL", "prosjekter"], "nb") == ["prosjekt", "SQL"]
    assert fjern_duplikater(["JavaScript", "JS"], "en") == ["JavaScript", "JS"]


def test_synonym_motsatt_retning():
    js = klassifiser("JS", "I write JavaScript daily.", "en")
    assert (js.klassifisering, js.synonym) == (D, "JavaScript")
    hlr = klassifiser("hjerte-lungeredning", "Kurs i HLR", "nb")
    assert (hlr.klassifisering, hlr.synonym) == (D, "HLR")


def test_sammensatt_grense():
    assert klassifiser("lærer", "lærerstudent", "nb").klassifisering == T
    assert klassifiser("data", "datasystemer", "nb").klassifisering == I


@pytest.mark.parametrize(
    ("a", "b", "sprak"), [("prosess", "prosesser", "nb"), ("process", "processes", "en")]
)
def test_samme_nokkelord_endelse_pa_den_ene_siden(a, b, sprak):
    assert samme_nokkelord(a, b, sprak, False)
    assert samme_nokkelord(b, a, sprak, False)


@pytest.mark.parametrize(
    ("a", "b", "sprak"), [("Scala", "Scale", "en"), ("data", "date", "nb"), ("CSS", "CS", "en")]
)
def test_samme_nokkelord_ulike(a, b, sprak):
    assert not samme_nokkelord(a, b, sprak, True)
    assert not samme_nokkelord(b, a, sprak, True)


def test_endelse_pa_nokkelordet():
    assert klassifiser("prosjekter", "Jeg ledet et prosjekt.", "nb").klassifisering == T


def test_kort_ord_tar_ikke_endelse():
    assert klassifiser("R", "Vi skal re seng.", "nb").klassifisering == I
    assert klassifiser("HLA", "Kurs i hjerte-lungeredning", "nb").klassifisering == I


def test_flere_ord_ma_sta_sammen():
    assert klassifiser("REST API", "We use REST. API design is fun.", "en").klassifisering == I
    assert klassifiser("Microsoft Excel", "Microsoft. Excel", "nb").klassifisering == D
    assert klassifiser("REST API", "REST\nAPI", "en").klassifisering == I
    assert klassifiser("REST API", "REST | API", "en").klassifisering == I


def test_c_sharp_og_c_pluss_pluss_er_ulike():
    assert fjern_duplikater(["C++", "C#", "C"], "en") == ["C++", "C#", "C"]
    assert klassifiser("C#", "Objective-C", "en").klassifisering == I
    assert klassifiser("C#", "Skrev C# hver dag.", "nb").klassifisering == T


def test_nokkelord_uten_ord():
    assert klassifiser("--", "-- og mer", "nb").klassifisering == I
    assert fjern_duplikater(["--", "..."], "nb") == ["--", "..."]


def test_tall_i_starten_er_ikke_listelinje():
    cv = "3.5 år med Excel. Ellers."
    assert finn_sitat("Excel", cv, "nb").tekst == "3.5 år med Excel."
    cv = "2019. Brukte Excel mye. Ellers."
    assert finn_sitat("Excel", cv, "nb").tekst == "Brukte Excel mye."


def test_ukjent_sprak():
    with pytest.raises(ValueError):
        klassifiser("Excel", "Excel", "de")
    with pytest.raises(ValueError):
        samme_nokkelord("a", "b", "sv", False)


def test_deterministisk():
    nokkelord = ["prosjekt", "Excel", "Microsoft Excel", "HLR", "Python"]
    cv = "- Excel\nJeg ledet prosjektet. Kurs i hjerte-lungeredning."
    forste = klassifiser_alle(nokkelord, cv, "nb")
    assert forste == klassifiser_alle(nokkelord, cv, "nb")
    assert [k.klassifisering for k in forste] == [T, T, D, D, I]
