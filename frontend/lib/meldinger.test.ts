import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

import {
  FEILKODER,
  KONTOTEKSTER,
  LAGRETEKSTER,
  MELDINGER,
  MERKNADER,
  markertSetningTekst,
  meldingFor,
  sporsmalTekst,
  sprakUliktTekst,
  tolkFeilsvar,
} from "./meldinger";

const FEILKODER_PY = fileURLToPath(new URL("../../backend/app/core/feilkoder.py", import.meta.url));

/** Leser medlemsnavnene i `class Feilkode(StrEnum)` fra backend. */
function backendKoder(): string[] {
  const kilde = readFileSync(FEILKODER_PY, "utf-8").replace(/\r\n/g, "\n");
  const start = kilde.indexOf("class Feilkode(StrEnum):");
  expect(start).toBeGreaterThanOrEqual(0);
  const koder: string[] = [];
  for (const linje of kilde.slice(start).split("\n").slice(1)) {
    if (linje.trim() === "") continue;
    if (!linje.startsWith("    ")) break; // slutten av klassen
    const treff = /^ {4}([A-Z][A-Z0-9_]*)\s*=\s*"/.exec(linje);
    if (treff) koder.push(treff[1]);
  }
  return koder;
}

describe("meldinger.ts mot feilkoder.py", () => {
  it("finner kodene i backend", () => {
    expect(backendKoder().length).toBeGreaterThanOrEqual(22);
  });

  it("har en tekst for hver kode i backend", () => {
    const mangler = backendKoder().filter((kode) => !(kode in MELDINGER));
    expect(mangler).toEqual([]);
  });

  it("har ingen koder som backend ikke kjenner", () => {
    expect([...FEILKODER].sort()).toEqual([...backendKoder()].sort());
  });

  it("gir ikke-tom tekst uten utropstegn for hver kode", () => {
    for (const kode of FEILKODER) {
      const tekst = meldingFor({ kode, felt: null, detaljer: null });
      expect(tekst.length).toBeGreaterThan(0);
      expect(tekst).not.toContain("!");
    }
    expect(MERKNADER.FA_NOKKELORD).toBe("Annonsen har få konkrete krav. Her er de vi fant.");
  });
});

describe("oppslag", () => {
  it("bruker teksten for INTERN_FEIL for ukjente koder", () => {
    const intern = meldingFor({ kode: "INTERN_FEIL", felt: null, detaljer: null });
    expect(meldingFor({ kode: "FINNES_IKKE", felt: null, detaljer: null })).toBe(intern);
    expect(meldingFor({ kode: 42 })).toBe(intern);
  });

  it("gjør alt utenfor kontrakten til INTERN_FEIL", () => {
    const intern = [{ kode: "INTERN_FEIL", felt: null, detaljer: null }];
    for (const kropp of [
      null,
      undefined,
      "<html>502 Bad Gateway</html>",
      {},
      { feil: [] },
      { feil: "TOM_TEKST" },
      { feil: [{ kode: "UKJENT" }] },
      { feil: [{ kode: "TOM_TEKST" }, "tull"] },
      { detail: "Not Found" },
    ]) {
      expect(tolkFeilsvar(kropp)).toEqual(intern);
    }
  });

  it("beholder gyldige feil", () => {
    expect(tolkFeilsvar({ feil: [{ kode: "TOM_TEKST", felt: "cv", detaljer: null }] })).toEqual([
      { kode: "TOM_TEKST", felt: "cv", detaljer: null },
    ]);
  });

  it("velger tekst for tomt felt etter felt", () => {
    expect(meldingFor({ kode: "TOM_TEKST", felt: "annonse", detaljer: null })).toBe(
      "Lim inn stillingsannonsen først.",
    );
    expect(meldingFor({ kode: "TOM_TEKST", felt: "cv", detaljer: null })).toBe(
      "Legg inn CV-en din først, som tekst eller PDF.",
    );
  });

  it("viser annonseteksten for TOM_TEKST bare når feltet er annonsen", () => {
    const annonse = "Lim inn stillingsannonsen først.";
    const cv = "Legg inn CV-en din først, som tekst eller PDF.";
    expect(meldingFor({ kode: "TOM_TEKST", felt: "pdf", detaljer: null })).toBe(cv);
    const noytral = meldingFor({ kode: "TOM_TEKST", felt: null, detaljer: null });
    expect(noytral).not.toBe(annonse);
    expect(noytral).not.toBe(cv);
    expect(meldingFor({ kode: "TOM_TEKST", felt: "epost", detaljer: null })).toBe(noytral);
  });

  it("legger ikke skylden på annonsen i SPRAK_IKKE_STOTTET uten felt", () => {
    expect(meldingFor({ kode: "SPRAK_IKKE_STOTTET", felt: null, detaljer: null })).toMatch(/^Teksten ser ut/);
    expect(meldingFor({ kode: "SPRAK_IKKE_STOTTET", felt: "annonse", detaljer: null })).toMatch(/^Annonsen ser ut/);
    expect(meldingFor({ kode: "SPRAK_IKKE_STOTTET", felt: "cv", detaljer: null })).toMatch(/^CV-en ser ut/);
  });

  it("bruker bare egne språknavn, ikke arvede egenskaper", () => {
    for (const kode of ["toString", "constructor", "__proto__", "hasOwnProperty"]) {
      const tekst = sprakUliktTekst({ cv: kode, annonse: "nb" });
      expect(tekst).toContain("ulike språk");
      expect(tekst).not.toContain("function");
    }
  });

  it("setter inn språkene i SPRAK_ULIKT", () => {
    expect(meldingFor({ kode: "SPRAK_ULIKT", felt: null, detaljer: { cv: "nb", annonse: "en" } })).toBe(
      "CV-en er på norsk, og annonsen er på engelsk. Seksti-sju sammenligner bare tekster på samme språk. " +
        "Lim inn CV-en på engelsk, eller velg en norsk annonse.",
    );
    expect(sprakUliktTekst({ cv: "en", annonse: "nb" })).toContain("CV-en er på engelsk, og annonsen er på norsk.");
    expect(sprakUliktTekst({ cv: undefined, annonse: "nb" })).toContain("ulike språk");
  });
});

describe("trinn 2-tekster", () => {
  it("spørsmålet står på CV-ens språk", () => {
    expect(sporsmalTekst("Power BI", "nb")).toBe(
      "Har du erfaring med Power BI? Legg det i så fall til selv.",
    );
    expect(sporsmalTekst("Docker", "en")).toBe(
      "Do you have experience with Docker? If so, add it yourself.",
    );
  });

  it("markert setning", () => {
    expect(markertSetningTekst("SQL")).toBe(
      "Denne setningen nevner «SQL», som ikke står i CV-en. Behold den bare hvis det stemmer.",
    );
  });
});

describe("registrering (FR-17)", () => {
  const ugyldig = (felt: string | null, grunn?: string) =>
    meldingFor({ kode: "UGYLDIG_FORESPORSEL", felt, detaljer: grunn ? { grunn } : null });

  it("gir egne tekster for e-post og passord", () => {
    expect(ugyldig("passord", "for_kort")).toBe("Passordet må være minst 8 tegn.");
    expect(ugyldig("passord", "for_langt")).toBe(
      "Passordet er for langt. Bruk høyst 72 byte; æ, ø og å teller som to, og enkelte tegn som fire.",
    );
    // Uten grunn: skjemaets ytre lengdegrense.
    expect(ugyldig("passord")).toBe(KONTOTEKSTER.passordForLangt);
    expect(ugyldig("passord", "ugyldig")).toBe("Passordet inneholder tegn som ikke kan brukes.");
    expect(ugyldig("epost", "ugyldig")).toBe(KONTOTEKSTER.epostUgyldig);
    expect(ugyldig("epost")).toBe(KONTOTEKSTER.epostUgyldig);
    expect(ugyldig("epost", "tom")).toBe(KONTOTEKSTER.epostTom);
  });

  it("gir egne tekster for navnet ved «Lagre» (FR-19)", () => {
    expect(ugyldig("navn", "tom")).toBe("Gi analysen et navn.");
    expect(ugyldig("navn", "for_langt")).toBe("Navnet kan ha høyst 120 tegn.");
    expect(ugyldig("navn")).toBe(LAGRETEKSTER.navnTomt);
  });

  it("beholder den generelle teksten uten felt", () => {
    expect(ugyldig(null)).toBe("Noe ved forespørselen var ikke slik vi ventet. Prøv igjen.");
    expect(ugyldig("cv")).toBe("Noe ved forespørselen var ikke slik vi ventet. Prøv igjen.");
  });

  it("har tekster for konto-kodene", () => {
    expect(meldingFor({ kode: "EPOST_I_BRUK", felt: "epost", detaljer: null })).toContain("Logg inn i stedet");
    expect(meldingFor({ kode: "SAMTYKKE_MANGLER", felt: null, detaljer: null })).toContain("Kryss av");
  });
});
