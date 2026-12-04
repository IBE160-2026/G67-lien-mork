import { describe, expect, it } from "vitest";
import { analyseReducer, lagringForKonto, STARTTILSTAND, type AnalyseTilstand } from "./AnalyseKontekst";
import type { AnalyseResultat, ForbedreSvar } from "./api";

/** Et minimalt Foreslå-svar fra trinn 2. */
const TRINN2: ForbedreSvar = {
  skrivemodus: "foresla",
  sprak: "nb",
  forslag: [],
  sporsmal: [{ type: "sporsmal", nokkelord_indeks: 0 }],
  brevdisposisjon: {
    innledning: [],
    motivasjon: [],
    relevant_erfaring: [
      {
        setninger: [{ tekst: "Excel.", markert_nokkelord: null }],
        sitater: [{ deler: [{ tekst: "Excel", uthevet: true }] }],
      },
    ],
    avslutning: [],
  },
  omskrivinger: [],
  brevutkast: null,
};

function resultat(overstyr: Partial<AnalyseResultat> = {}): AnalyseResultat {
  return {
    cv: "CV-tekst",
    annonse: "Annonsetekst",
    sprak: "nb",
    stillingstittel: "Trainee økonomi",
    nokkelord: [],
    score: 58,
    fordeling: { treff: 7, delvis_treff: 1, ikke_funnet: 5 },
    gap: [],
    merknader: [],
    nokkelord_token: "token-1",
    nokkelord_gjenbrukt: false,
    trinn2_tilgjengelig: false,
    endring: null,
    ...overstyr,
  };
}

/** Tilstand etter en analyse, med trinn 2-svar og lagring. */
function etterAnalyse(): AnalyseTilstand {
  let tilstand = analyseReducer(STARTTILSTAND, { type: "analyse_fullfort", resultat: resultat() });
  tilstand = analyseReducer(tilstand, { type: "trinn2_fullfort", trinn2: TRINN2 });
  tilstand = analyseReducer(tilstand, {
    type: "lagret",
    analyse_id: "id-1",
    lagret_cv_id: "cv-1",
    konto: "a@eksempel.no",
  });
  return tilstand;
}

describe("analyseReducer", () => {
  it("starter tom", () => {
    expect(STARTTILSTAND).toStrictEqual({
      annonse: "",
      cv: "",
      resultat: null,
      nokkelord_token: null,
      trinn2: null,
      trinn2_grense: false,
      ki_info_vist: false,
      analyse_id: null,
      lagret_cv_id: null,
      lagret_for: null,
      forrige: null,
      ny_analyse: false,
    });
  });

  it("analyse_fullfort lagrer tekstene, resultatet og tokenet", () => {
    const svar = resultat();
    const tilstand = analyseReducer(
      { ...STARTTILSTAND, cv: "rå cv\r\n", annonse: "rå annonse" },
      { type: "analyse_fullfort", resultat: svar },
    );
    expect(tilstand.resultat).toBe(svar);
    expect(tilstand.cv).toBe("CV-tekst");
    expect(tilstand.annonse).toBe("Annonsetekst");
    expect(tilstand.nokkelord_token).toBe("token-1");
    expect(tilstand.forrige).toBeNull();
    expect(tilstand.ny_analyse).toBe(false);
  });

  it("analyse_fullfort tømmer trinn 2 og lagring, og husker forrige resultat", () => {
    const forste = etterAnalyse();
    const nytt = resultat({ score: 65, nokkelord_token: "token-2" });
    const tilstand = analyseReducer(forste, { type: "analyse_fullfort", resultat: nytt });
    expect(tilstand.resultat).toBe(nytt);
    expect(tilstand.forrige).toBe(forste.resultat);
    expect(tilstand.trinn2).toBeNull();
    expect(tilstand.analyse_id).toBeNull();
    expect(tilstand.nokkelord_token).toBe("token-2");
  });

  it("annonse_endret etter analyse_fullfort tømmer token, trinn 2 og analyse_id", () => {
    const tilstand = analyseReducer(etterAnalyse(), { type: "annonse_endret", annonse: "Ny annonse" });
    expect(tilstand.annonse).toBe("Ny annonse");
    expect(tilstand.nokkelord_token).toBeNull();
    expect(tilstand.trinn2).toBeNull();
    expect(tilstand.analyse_id).toBeNull();
    // Resultatet og CV-en blir stående.
    expect(tilstand.resultat?.score).toBe(58);
    expect(tilstand.cv).toBe("CV-tekst");
  });

  it("cv_endret tømmer trinn 2 og analyse_id, men beholder tokenet", () => {
    const tilstand = analyseReducer(etterAnalyse(), { type: "cv_endret", cv: "Ny CV" });
    expect(tilstand.cv).toBe("Ny CV");
    expect(tilstand.trinn2).toBeNull();
    expect(tilstand.analyse_id).toBeNull();
    expect(tilstand.lagret_cv_id).toBeNull();
    expect(tilstand.lagret_for).toBeNull();
    expect(tilstand.nokkelord_token).toBe("token-1");
  });

  it("cv_endret med en lagret CV husker CV-ens id for kontoen, men aldri analyse_id", () => {
    const tilstand = analyseReducer(etterAnalyse(), {
      type: "cv_endret",
      cv: "Lagret CV",
      lagret_cv: { id: "cv-9", konto: "b@eksempel.no" },
    });
    expect(tilstand.cv).toBe("Lagret CV");
    expect(tilstand.analyse_id).toBeNull();
    expect(lagringForKonto(tilstand, "b@eksempel.no")).toEqual({ analyse_id: null, lagret_cv_id: "cv-9" });
    expect(lagringForKonto(tilstand, "a@eksempel.no")).toEqual({ analyse_id: null, lagret_cv_id: null });
    // Tom annonse etterpå (Historikk → Analyse) beholder den lagrede CV-en.
    const medTomAnnonse = analyseReducer(tilstand, { type: "annonse_endret", annonse: "" });
    expect([medTomAnnonse.lagret_cv_id, medTomAnnonse.lagret_for]).toEqual(["cv-9", "b@eksempel.no"]);
    // En ny endring av teksten glemmer den lagrede CV-en.
    expect(analyseReducer(tilstand, { type: "cv_endret", cv: "Lagret CV." }).lagret_cv_id).toBeNull();
  });

  it("lagring_glemt tømmer bare analyse_id; CV-en kan fortsatt gjenbrukes", () => {
    const tilstand = analyseReducer(etterAnalyse(), { type: "lagring_glemt" });
    expect(tilstand).toStrictEqual({ ...etterAnalyse(), analyse_id: null });
  });

  it("lagringForKonto gir id-ene bare for kontoen som lagret dem", () => {
    const tilstand = etterAnalyse();
    expect(lagringForKonto(tilstand, "a@eksempel.no")).toEqual({ analyse_id: "id-1", lagret_cv_id: "cv-1" });
    expect(lagringForKonto(tilstand, "b@eksempel.no")).toEqual({ analyse_id: null, lagret_cv_id: null });
    expect(lagringForKonto(tilstand, null)).toEqual({ analyse_id: null, lagret_cv_id: null });
    expect(lagringForKonto(STARTTILSTAND, "a@eksempel.no")).toEqual({ analyse_id: null, lagret_cv_id: null });
  });

  it("trinn2_fullfort, ki_info_bekreftet og lagret setter bare sitt felt", () => {
    const start = analyseReducer(STARTTILSTAND, { type: "analyse_fullfort", resultat: resultat() });
    const trinn2 = analyseReducer(start, { type: "trinn2_fullfort", trinn2: TRINN2 });
    expect(trinn2).toStrictEqual({ ...start, trinn2: TRINN2 });
    const grense = analyseReducer(start, { type: "trinn2_grense_nadd" });
    expect(grense).toStrictEqual({ ...start, trinn2_grense: true });
    const ki = analyseReducer(start, { type: "ki_info_bekreftet" });
    expect(ki).toStrictEqual({ ...start, ki_info_vist: true });
    const lagret = analyseReducer(start, {
      type: "lagret",
      analyse_id: "id-9",
      lagret_cv_id: "cv-9",
      konto: "a@eksempel.no",
    });
    expect(lagret).toStrictEqual({
      ...start,
      analyse_id: "id-9",
      lagret_cv_id: "cv-9",
      lagret_for: "a@eksempel.no",
    });
  });

  it("trinn2_grense tømmes når CV-en eller annonsen endres", () => {
    const naadd = analyseReducer(etterAnalyse(), { type: "trinn2_grense_nadd" });
    expect(naadd.trinn2_grense).toBe(true);
    expect(analyseReducer(naadd, { type: "cv_endret", cv: "Ny CV" }).trinn2_grense).toBe(false);
    expect(analyseReducer(naadd, { type: "annonse_endret", annonse: "Ny" }).trinn2_grense).toBe(false);
    expect(analyseReducer(naadd, { type: "nullstill" }).trinn2_grense).toBe(false);
    // Andre handlinger lar den stå.
    expect(analyseReducer(naadd, { type: "ki_info_bekreftet" }).trinn2_grense).toBe(true);
  });

  it("analyse_fullfort beholder trinn2_grense (også med andre tekster i resultatet)", () => {
    const naadd = analyseReducer(etterAnalyse(), { type: "trinn2_grense_nadd" });
    const ny = analyseReducer(naadd, { type: "analyse_fullfort", resultat: resultat({ score: 70 }) });
    expect(ny.trinn2_grense).toBe(true);
    expect(ny.trinn2).toBeNull();
    const annen = analyseReducer(naadd, {
      type: "analyse_fullfort",
      resultat: resultat({ cv: "Annen CV", annonse: "Annen annonse" }),
    });
    expect(annen.trinn2_grense).toBe(true);
  });

  it("nullstill gir starttilstanden", () => {
    expect(analyseReducer(etterAnalyse(), { type: "nullstill" })).toStrictEqual(STARTTILSTAND);
  });

  it("endrer aldri tilstanden den får inn", () => {
    const forste = etterAnalyse();
    const kopi = structuredClone(forste);
    analyseReducer(forste, { type: "annonse_endret", annonse: "x" });
    analyseReducer(forste, { type: "cv_endret", cv: "y" });
    analyseReducer(forste, { type: "nullstill" });
    expect(forste).toStrictEqual(kopi);
  });

  it("analyse_fullfort husker om resultatet kom fra en ny analyse", () => {
    const forste = analyseReducer(STARTTILSTAND, { type: "analyse_fullfort", resultat: resultat() });
    const ny = analyseReducer(forste, { type: "analyse_fullfort", resultat: resultat(), ny_analyse: true });
    expect(ny.ny_analyse).toBe(true);
    const igjen = analyseReducer(ny, { type: "analyse_fullfort", resultat: resultat() });
    expect(igjen.ny_analyse).toBe(false);
  });
});
