"""Pydantic-modellene for trinn 2 (AD-11): minst ett sitat per forslag, omskriving,
erfaringspunkt og avsnitt, både i porten og i API-svaret."""

import pytest
from pydantic import ValidationError

from app.adapters.sprakmodell.port import (
    MAKS_FORSLAG,
    Avsnitt,
    Brevdisposisjon,
    Brevutkast,
    Erfaringspunkt,
    ForeslaSvar,
    Forslag,
    Omskriving,
    SkrivOmSvar,
)
from app.api.skjema import (
    AvsnittUt,
    BrevutkastUt,
    ErfaringspunktUt,
    ForbedreSvar,
    ForslagUt,
    Sporsmal,
)

SITAT = {"deler": [{"tekst": "Excel", "uthevet": True}]}


def test_avsnitt_uten_sitater_avvises():
    with pytest.raises(ValidationError):
        Avsnitt(setninger=["Jeg har brukt SQL i flere prosjekter."], sitater=[])
    with pytest.raises(ValidationError):
        Avsnitt(setninger=[], sitater=["Excel"])


def test_erfaringspunkt_uten_sitater_avvises():
    with pytest.raises(ValidationError):
        Erfaringspunkt(tekst="Kundeservice", sitater=[])


@pytest.mark.parametrize("modell", [Forslag, Omskriving])
def test_forslag_og_omskriving_uten_sitat_avvises(modell):
    felt = {"rad": "x"} if modell is Forslag else {"omskrevet": "x"}
    with pytest.raises(ValidationError):
        modell(nokkelord_indeks=0, sitat="", **felt)
    with pytest.raises(ValidationError):
        modell.model_validate({"nokkelord_indeks": 0, **felt})


def test_brev_krever_innhold():
    with pytest.raises(ValidationError):
        Brevutkast(avsnitt=[])
    with pytest.raises(ValidationError):
        Brevdisposisjon(innledning=[], motivasjon=[], relevant_erfaring=[], avslutning=[])


def test_hoyst_atte_forslag():
    forslag = [Forslag(nokkelord_indeks=0, sitat="Excel", rad="r")] * (MAKS_FORSLAG + 1)
    disposisjon = Brevdisposisjon(
        innledning=[],
        motivasjon=[],
        relevant_erfaring=[Erfaringspunkt(tekst="t", sitater=["Excel"])],
        avslutning=[],
    )
    with pytest.raises(ValidationError):
        ForeslaSvar(forslag=forslag, brevdisposisjon=disposisjon)
    assert ForeslaSvar(forslag=forslag[:MAKS_FORSLAG], brevdisposisjon=disposisjon)


def test_modellene_har_ikke_sporsmal():
    """Språkmodellen lager aldri spørsmål (AD-11)."""
    assert "sporsmal" not in ForeslaSvar.model_fields
    assert "sporsmal" not in SkrivOmSvar.model_fields


def test_api_modellene_krever_sitater():
    with pytest.raises(ValidationError):
        AvsnittUt(setninger=[{"tekst": "a", "markert_nokkelord": None}], sitater=[])
    with pytest.raises(ValidationError):
        ErfaringspunktUt(setninger=[{"tekst": "a", "markert_nokkelord": None}], sitater=[])
    with pytest.raises(ValidationError):
        ForslagUt.model_validate({"nokkelord_indeks": 0, "rad": "r"})
    with pytest.raises(ValidationError):
        BrevutkastUt(avsnitt=[])
    with pytest.raises(ValidationError):
        Sporsmal(type="annet", nokkelord_indeks=0)


def test_forbedresvar_gyldig_form():
    svar = ForbedreSvar(
        skrivemodus="skriv_om",
        sprak="nb",
        forslag=[],
        sporsmal=[{"type": "sporsmal", "nokkelord_indeks": 4}],
        brevdisposisjon=None,
        omskrivinger=[{"nokkelord_indeks": 0, "sitat": SITAT, "omskrevet": "Microsoft Excel"}],
        brevutkast={
            "avsnitt": [
                {
                    "setninger": [{"tekst": "Jeg kan SQL.", "markert_nokkelord": "SQL"}],
                    "sitater": [SITAT],
                }
            ]
        },
    )
    assert svar.brevutkast is not None
    assert svar.brevutkast.avsnitt[0].setninger[0].markert_nokkelord == "SQL"


@pytest.mark.parametrize("indeks", [-1, True, "1", 1.5])
def test_nokkelord_indeks_er_et_ikke_negativt_heltall(indeks):
    with pytest.raises(ValidationError):
        Forslag(nokkelord_indeks=indeks, sitat="Excel", rad="r")
    with pytest.raises(ValidationError):
        Omskriving(nokkelord_indeks=indeks, sitat="Excel", omskrevet="o")


def test_blank_tekst_avvises_og_tekst_trimmes():
    for blank in ["", "  ", "\n"]:
        with pytest.raises(ValidationError):
            Forslag(nokkelord_indeks=0, sitat="Excel", rad=blank)
        with pytest.raises(ValidationError):
            Omskriving(nokkelord_indeks=0, sitat="Excel", omskrevet=blank)
        with pytest.raises(ValidationError):
            Erfaringspunkt(tekst=blank, sitater=["Excel"])
        with pytest.raises(ValidationError):
            Avsnitt(setninger=["Ok.", blank], sitater=["Excel"])
        with pytest.raises(ValidationError):
            Brevdisposisjon(
                innledning=[blank],
                motivasjon=[],
                relevant_erfaring=[Erfaringspunkt(tekst="t", sitater=["Excel"])],
                avslutning=[],
            )
    assert Forslag(nokkelord_indeks=0, sitat="Excel", rad="  Råd. ").rad == "Råd."


def test_hoyst_atte_omskrivinger():
    omskrivinger = [Omskriving(nokkelord_indeks=0, sitat="Excel", omskrevet="o")]
    brev = Brevutkast(avsnitt=[Avsnitt(setninger=["s."], sitater=["Excel"])])
    with pytest.raises(ValidationError):
        SkrivOmSvar(omskrivinger=omskrivinger * (MAKS_FORSLAG + 1), brevutkast=brev)
    assert SkrivOmSvar(omskrivinger=omskrivinger * MAKS_FORSLAG, brevutkast=brev)


_AVSNITT = {"setninger": [{"tekst": "s.", "markert_nokkelord": None}], "sitater": [SITAT]}
_DISPOSISJON = {
    "innledning": [],
    "motivasjon": [],
    "relevant_erfaring": [_AVSNITT],
    "avslutning": [],
}
_OMSKRIVING = {"nokkelord_indeks": 0, "sitat": SITAT, "omskrevet": "o"}
_FORSLAG = {"nokkelord_indeks": 0, "sitat": SITAT, "rad": "r"}


@pytest.mark.parametrize(
    ("skrivemodus", "feil"),
    [
        ("foresla", {"omskrivinger": [_OMSKRIVING]}),
        ("foresla", {"brevutkast": {"avsnitt": [_AVSNITT]}}),
        ("skriv_om", {"forslag": [_FORSLAG]}),
        ("skriv_om", {"brevdisposisjon": _DISPOSISJON}),
    ],
)
def test_forbedresvar_avviser_felter_fra_den_andre_modusen(skrivemodus, feil):
    felt = {
        "skrivemodus": skrivemodus,
        "sprak": "nb",
        "forslag": [],
        "sporsmal": [],
        "brevdisposisjon": None,
        "omskrivinger": [],
        "brevutkast": None,
    }
    ForbedreSvar(**felt)
    with pytest.raises(ValidationError):
        ForbedreSvar(**{**felt, **feil})
