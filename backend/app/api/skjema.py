"""Pydantic-modellene for API-et. Fasit for de genererte TypeScript-typene (AD-16)."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StatusSvar(BaseModel):
    demomodus: bool
    prompt_versjon: str
    modell: str


class FeilElement(BaseModel):
    kode: str
    felt: str | None = None
    detaljer: dict[str, Any] | None = None


class FeilSvar(BaseModel):
    feil: list[FeilElement]


class TestparSvar(BaseModel):
    """Et testpar for demoskjermen. Fasiten er aldri med (AD-8)."""

    id: str
    fagfelt: str
    stillingstittel: str
    sprak: Literal["nb", "en"]
    cv: str
    annonse: str


Sprak = Literal["nb", "en"]
KlassifiseringVerdi = Literal["treff", "delvis_treff", "ikke_funnet"]
Merknad = Literal["FA_NOKKELORD"]


class CvSvar(BaseModel):
    """`POST /api/cv/pdf` (AD-22): den kanoniske teksten som ble lest ut av PDF-en."""

    cv: str


class AnalyseForesporsel(BaseModel):
    """`POST /api/analyse` (AD-21). Innholdsgrenser sjekkes i services, ikke her (AD-15).

    Ukjente felter (f.eks. `testpar_id`) avvises med `UGYLDIG_FORESPORSEL`."""

    model_config = ConfigDict(extra="forbid")

    cv: str
    annonse: str
    nokkelord: list[str] | None = None
    nokkelord_token: str | None = None
    forrige_cv: str | None = None


class SitatDel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tekst: str
    uthevet: bool


class Sitat(BaseModel):
    """Segmenter av sitatet, aldri tegnposisjoner (AD-21)."""

    model_config = ConfigDict(from_attributes=True)

    deler: list[SitatDel]


class NokkelordResultat(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    indeks: int
    tekst: str
    klassifisering: KlassifiseringVerdi
    sitat: Sitat | None
    synonym: str | None
    annonse_sitat: Sitat | None


class Fordeling(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    treff: int
    delvis_treff: int
    ikke_funnet: int


class EndretNokkelord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    indeks: int
    fra: KlassifiseringVerdi
    til: KlassifiseringVerdi


class Endring(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    forrige_score: int
    ny_score: int
    endrede: list[EndretNokkelord]


class AnalyseResultat(BaseModel):
    """Analysekontrakten (AD-21). Samme form i Resultat, Forbedre, lagring og historikk."""

    model_config = ConfigDict(from_attributes=True)

    cv: str
    annonse: str
    sprak: Sprak
    stillingstittel: str
    nokkelord: list[NokkelordResultat]
    score: int
    fordeling: Fordeling
    gap: list[int]
    merknader: list[Merknad]
    nokkelord_token: str
    nokkelord_gjenbrukt: bool
    trinn2_tilgjengelig: bool
    endring: Endring | None


# --- Trinn 2 (AD-11, AD-20) ---------------------------------------------------------------
# Svaret etter sitatkontrollen. Minst ett sitat per forbedringsforslag, omskrevet tekst,
# erfaringspunkt og avsnitt. Sitater er segmenter med nøkkelordet uthevet der det står.

Skrivemodus = Literal["foresla", "skriv_om"]


class ForbedreForesporsel(BaseModel):
    """`POST /api/forbedre` (AD-20). Aldri klassifisering, score eller sitater fra klienten.

    Manglende eller ugyldig `nokkelord_token` gir `NOKKELORD_UGYLDIG` fra servicen."""

    model_config = ConfigDict(extra="forbid")

    cv: str
    annonse: str
    nokkelord: list[str] | None = None
    nokkelord_token: str | None = None
    skrivemodus: Skrivemodus


class ForslagUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nokkelord_indeks: int
    sitat: Sitat
    rad: str


class OmskrivingUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nokkelord_indeks: int
    sitat: Sitat
    omskrevet: str


class Setning(BaseModel):
    """En setning i brevet eller brevdisposisjonen.

    `markert_nokkelord` er det første nøkkelordet som er Ikke funnet som setningen nevner
    (etter Treff-regelen, også via synonym), i nøkkelordenes rekkefølge; ellers `None`."""

    model_config = ConfigDict(from_attributes=True)

    tekst: str
    markert_nokkelord: str | None


class ErfaringspunktUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    setninger: list[Setning] = Field(min_length=1)
    sitater: list[Sitat] = Field(min_length=1)


class BrevdisposisjonUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    innledning: list[Setning]
    motivasjon: list[Setning]
    relevant_erfaring: list[ErfaringspunktUt] = Field(min_length=1)
    avslutning: list[Setning]


class AvsnittUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    setninger: list[Setning] = Field(min_length=1)
    sitater: list[Sitat] = Field(min_length=1)


class BrevutkastUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    avsnitt: list[AvsnittUt] = Field(min_length=1)


class Sporsmal(BaseModel):
    """Spørsmål for et nøkkelord som er Ikke funnet. Teksten står i `meldinger.ts`."""

    model_config = ConfigDict(from_attributes=True)

    type: Literal["sporsmal"]
    nokkelord_indeks: int


class ForbedreSvar(BaseModel):
    """Svaret fra `POST /api/forbedre` (AD-20). Felter som ikke hører til modusen er tomme."""

    model_config = ConfigDict(from_attributes=True)

    skrivemodus: Skrivemodus
    sprak: Sprak
    forslag: list[ForslagUt]
    sporsmal: list[Sporsmal]
    brevdisposisjon: BrevdisposisjonUt | None
    omskrivinger: list[OmskrivingUt]
    brevutkast: BrevutkastUt | None

    @model_validator(mode="after")
    def _bare_felter_for_modusen(self) -> "ForbedreSvar":
        if self.skrivemodus == "foresla":
            if self.omskrivinger or self.brevutkast is not None:
                raise ValueError("Foreslå har ikke omskrivinger eller brevutkast")
        elif self.forslag or self.brevdisposisjon is not None:
            raise ValueError("Skriv om har ikke forslag eller brevdisposisjon")
        return self


# --- Konto (AD-13, FR-17) ------------------------------------------------------------------


class KontoForesporsel(BaseModel):
    """`POST /api/konto`. Alt annet enn `samtykke: true` regnes som manglende samtykke
    (`SAMTYKKE_MANGLER`); e-post og passord sjekkes i `services/konto.py`."""

    model_config = ConfigDict(extra="forbid")

    # Ytre grenser mot store kropper; over dem gir `UGYLDIG_FORESPORSEL` med feltet.
    # Servicen har de egentlige reglene (e-post høyst 254 tegn, passord høyst 72 byte).
    epost: str = Field(max_length=320)
    passord: str = Field(max_length=1024)
    samtykke: bool = False

    @field_validator("samtykke", mode="before")
    @classmethod
    def _bare_true(cls, verdi: Any) -> bool:
        return verdi is True


class InnloggingForesporsel(BaseModel):
    """`POST /api/konto/logg-inn`. Feil adresse og feil passord gir samme svar
    (`FEIL_INNLOGGING`); grensene her er bare ytre vern mot store kropper."""

    model_config = ConfigDict(extra="forbid")

    epost: str = Field(max_length=320)
    passord: str = Field(max_length=1024)


class KontoUt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    epost: str


class KontoSvar(BaseModel):
    konto: KontoUt


# --- Lagrede analyser (FR-19, AD-19) ----------------------------------------------------------


class LagreAnalyseForesporsel(BaseModel):
    """`POST /api/analyser` og `PUT /api/analyser/{id}` (AD-19).

    Aldri score eller klassifisering fra klienten: tjeneren regner analysen på nytt med
    nøkkelordene fra et gyldig token (ellers `NOKKELORD_UGYLDIG`). `trinn2` er svaret fra
    `POST /api/forbedre` slik klienten fikk det; sitatene kontrolleres på nytt mot CV-en
    (`SITATKONTROLL_FEILET`). `navn` må ha 1–120 tegn etter at mellomrom først og sist er
    fjernet; det sjekkes i servicen. Ukjente felter (f.eks. `score`) avvises.

    Lengdene her er bare ytre vern mot store kropper (`UGYLDIG_FORESPORSEL`); de egentlige
    innholdsgrensene (15 000 tegn i annonsen, 120 i navnet) sjekkes i services (AD-15)."""

    model_config = ConfigDict(extra="forbid")

    navn: str = Field(max_length=500)
    cv: str = Field(max_length=100_000)
    annonse: str = Field(max_length=100_000)
    nokkelord: list[Annotated[str, Field(max_length=200)]] = Field(max_length=15)
    nokkelord_token: str = Field(max_length=2_000)
    lagret_cv_id: str | None = Field(default=None, max_length=64)
    trinn2: ForbedreSvar | None = None


class LagretAnalyseSvar(BaseModel):
    """Den lagrede analysen og CV-en den peker på. Klienten sender `lagret_cv_id` med neste
    lagring i samme økt, så samme CV ikke lagres to ganger (AD-19)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    navn: str
    lagret_cv_id: str


# --- Historikk (FR-20, AD-19) -----------------------------------------------------------------


class AnalyseOversiktUt(BaseModel):
    """En rad i `GET /api/analyser`, nyeste først. `opprettet` er ISO 8601 i UTC."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    navn: str
    score: int
    sprak: Sprak
    opprettet: str
    lagret_cv_id: str


class LagretAnalyseUt(BaseModel):
    """`GET /api/analyser/{id}`: øyeblikksbildet slik det ble lagret, aldri regnet på nytt."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    navn: str
    sprak: Sprak
    opprettet: str
    resultat: AnalyseResultat
    trinn2: ForbedreSvar | None
    lagret_cv_id: str


class LagretCvOversiktUt(BaseModel):
    """En rad i `GET /api/cver`, uten tekst."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    sprak: Sprak
    opprettet: str


class LagretCvUt(BaseModel):
    """`GET /api/cver/{id}`: den lagrede CV-en med tekst. Teksten brukes aldri som
    `lagret_cv_id` i trinn 1 eller 2; klienten poster den som vanlig tekst (AD-19)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    sprak: Sprak
    opprettet: str
    cv: str


# --- Tilbakevendende gap (FR-21) ---------------------------------------------------------------


class TilbakevendendeGapUt(BaseModel):
    """Et nøkkelord som er Ikke funnet i `antall` av kontoens `av` lagrede analyser på
    `sprak` («SQL: Ikke funnet i 3 av 5 analyser»). `tekst` er formen fra den nyeste av dem."""

    model_config = ConfigDict(from_attributes=True)

    tekst: str
    sprak: Sprak
    antall: int
    av: int


class GapSvar(BaseModel):
    """`GET /api/gap`: tilbakevendende gap, størst først. Regnes ut ved lesing, lagres aldri."""

    gap: list[TilbakevendendeGapUt]


# --- Mine data (FR-22) ---------------------------------------------------------------------------


class MineDataKontoUt(BaseModel):
    """Det som er lagret om selve kontoen. Tidspunktene er ISO 8601 i UTC."""

    model_config = ConfigDict(from_attributes=True)

    epost: str
    samtykke_tid: str
    opprettet: str


class MineDataCvUt(BaseModel):
    """En lagret CV i Mine data: `utdrag` er de første 80 tegnene av teksten."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    sprak: Sprak
    opprettet: str
    utdrag: str


class MineDataUt(BaseModel):
    """`GET /api/mine-data`: alt som er lagret om kontoen, nyeste først. Antallet CV-er og
    analyser er det samme som antallet rader i databasen."""

    model_config = ConfigDict(from_attributes=True)

    konto: MineDataKontoUt
    cver: list[MineDataCvUt]
    analyser: list[AnalyseOversiktUt]
