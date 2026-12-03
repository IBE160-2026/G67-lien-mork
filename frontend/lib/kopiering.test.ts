import { describe, expect, it } from "vitest";
import type { NokkelordResultat } from "./api";
import {
  brevdisposisjonTekst,
  brevutkastTekst,
  forslagTekst,
  gapanalyseTekst,
  gapNokkelord,
  harInnhold,
  omskrivingTekst,
  sitatTekst,
} from "./kopiering";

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

const SITAT = { deler: [{ tekst: "Daglig ", uthevet: false }, { tekst: "kundeservice", uthevet: true }] };

function setning(tekst: string, markert: string | null = null) {
  return { tekst, markert_nokkelord: markert };
}

describe("forslagTekst og omskrivingTekst", () => {
  it("gir bare rådet, uten nøkkelord og sitat", () => {
    expect(forslagTekst({ rad: "  Skriv hvor mange kunder du hjalp. " })).toBe(
      "Skriv hvor mange kunder du hjalp.",
    );
  });

  it("gir bare den omskrevne teksten", () => {
    const omskriving = { nokkelord_indeks: 0, sitat: SITAT, omskrevet: "Ga kundeservice hver dag." };
    expect(omskrivingTekst(omskriving)).toBe("Ga kundeservice hver dag.");
    expect(omskrivingTekst(omskriving)).not.toContain("Daglig");
  });
});

describe("brevdisposisjonTekst", () => {
  it("gir deler med overskrift og kulepunkter, uten «Bygger på» og markering", () => {
    const tekst = brevdisposisjonTekst({
      innledning: [setning("Jeg søker stillingen."), setning("Den passer meg.")],
      motivasjon: [setning("Jeg liker tall.")],
      relevant_erfaring: [
        { setninger: [setning("Kundeservice i tre år.")], sitater: [SITAT] },
        { setninger: [setning("Jeg kan SAP.", "SAP")], sitater: [SITAT] },
      ],
      avslutning: [setning("Jeg ser fram til å høre fra dere.")],
    });
    expect(tekst).toBe(
      [
        "Innledning\nJeg søker stillingen. Den passer meg.",
        "Motivasjon\nJeg liker tall.",
        "Relevant erfaring\n- Kundeservice i tre år.\n- Jeg kan SAP.",
        "Avslutning\nJeg ser fram til å høre fra dere.",
      ].join("\n\n"),
    );
    expect(tekst).not.toContain("Bygger på");
    expect(tekst).not.toContain("Daglig");
    expect(tekst).not.toContain("⚠");
  });

  it("hopper over tomme deler", () => {
    expect(
      brevdisposisjonTekst({
        innledning: [],
        motivasjon: [setning(" ")],
        relevant_erfaring: [{ setninger: [setning("Ett punkt.")], sitater: [SITAT] }],
        avslutning: [],
      }),
    ).toBe("Relevant erfaring\n- Ett punkt.");
  });
});

describe("brevutkastTekst", () => {
  it("skiller avsnittene med en tom linje, uten markering og sitater", () => {
    const tekst = brevutkastTekst({
      avsnitt: [
        { setninger: [setning("Hei."), setning("Jeg søker.")], sitater: [SITAT] },
        { setninger: [setning("Jeg kan SAP.", "SAP"), setning("Og Excel.")], sitater: [SITAT] },
      ],
    });
    expect(tekst).toBe("Hei. Jeg søker.\n\nJeg kan SAP. Og Excel.");
    expect(tekst).not.toMatch(/⚠|Denne setningen|Bygger på|Daglig/);
  });

  it("gir tom tekst uten avsnitt", () => {
    expect(brevutkastTekst({ avsnitt: [] })).toBe("");
  });
});
