import { describe, expect, it } from "vitest";
import type { NokkelordResultat } from "./api";
import { gapanalyseTekst, gapNokkelord, harInnhold, sitatTekst } from "./kopiering";

function ord(indeks: number, tekst: string, annonse?: string): NokkelordResultat {
  return {
    indeks,
    tekst,
    klassifisering: "ikke_funnet",
    sitat: null,
    synonym: null,
    annonse_sitat: annonse
      ? {
          deler: [
            { tekst: "Hjelpe til med ", uthevet: false },
            { tekst: annonse, uthevet: true },
            { tekst: " for butikkene", uthevet: false },
          ],
        }
      : null,
  };
}

describe("sitatTekst", () => {
  it("setter sammen delene uten markering", () => {
    expect(
      sitatTekst({
        deler: [
          { tekst: "Daglig ", uthevet: false },
          { tekst: "kundeservice", uthevet: true },
          { tekst: " og oppfølging", uthevet: false },
        ],
      }),
    ).toBe("Daglig kundeservice og oppfølging");
  });

  it("gir tom tekst for et tomt sitat", () => {
    expect(sitatTekst({ deler: [] })).toBe("");
  });
});

describe("harInnhold", () => {
  it("er usann for manglende, tomme og blanke sitater", () => {
    expect(harInnhold(null)).toBe(false);
    expect(harInnhold({ deler: [] })).toBe(false);
    expect(harInnhold({ deler: [{ tekst: "", uthevet: true }, { tekst: " \n", uthevet: false }] })).toBe(
      false,
    );
  });

  it("er sann når én del har tegn", () => {
    expect(harInnhold({ deler: [{ tekst: " ", uthevet: false }, { tekst: "SQL", uthevet: true }] })).toBe(
      true,
    );
  });
});

describe("gapNokkelord", () => {
  it("følger gap-rekkefølgen og hopper over ukjente indekser", () => {
    const nokkelord = [ord(0, "a"), ord(1, "b"), ord(2, "c")];
    expect(gapNokkelord({ gap: [2, 9, 0], nokkelord }).map((o) => o.tekst)).toEqual(["c", "a"]);
  });
});

describe("gapanalyseTekst", () => {
  it("gir nummererte linjer med annonseutdrag som ren tekst", () => {
    const nokkelord = [ord(0, "regnskap"), ord(8, "budsjettering", "budsjettering"), ord(12, "SQL")];
    expect(gapanalyseTekst({ gap: [8, 12], nokkelord })).toBe(
      "1. budsjettering – Annonsen: «Hjelpe til med budsjettering for butikkene»\n2. SQL",
    );
  });

  it("har ingen markering eller HTML", () => {
    const tekst = gapanalyseTekst({ gap: [1], nokkelord: [ord(1, "x", "budsjettering")] });
    expect(tekst).not.toMatch(/<|>|\*|_/);
  });

  it("behandler et tomt annonseutdrag som manglende", () => {
    const tomt = { ...ord(3, "Docker"), annonse_sitat: { deler: [] } };
    const blankt = {
      ...ord(4, "SQL"),
      annonse_sitat: { deler: [{ tekst: "  \n ", uthevet: false }] },
    };
    expect(gapanalyseTekst({ gap: [3, 4], nokkelord: [tomt, blankt] })).toBe("1. Docker\n2. SQL");
  });

  it("slår sammen mellomrom og linjeskift i annonseutdraget", () => {
    const linjer = {
      ...ord(0, "SQL"),
      annonse_sitat: {
        deler: [
          { tekst: "Erfaring med\n  ", uthevet: false },
          { tekst: "SQL", uthevet: true },
          { tekst: "\ter en  fordel ", uthevet: false },
        ],
      },
    };
    expect(gapanalyseTekst({ gap: [0], nokkelord: [linjer] })).toBe(
      "1. SQL – Annonsen: «Erfaring med SQL er en fordel»",
    );
  });

  it("gir tom tekst uten gap", () => {
    expect(gapanalyseTekst({ gap: [], nokkelord: [ord(0, "a")] })).toBe("");
  });
});
