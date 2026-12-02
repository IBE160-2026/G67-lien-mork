import { describe, expect, it } from "vitest";
import type { AnalyseResultat } from "./api";
import { endredeLinjer, nokkelordTekster, scoreDelta } from "./endring";

type Nokkelord = AnalyseResultat["nokkelord"][number];

function ord(indeks: number, tekst: string): Nokkelord {
  return { indeks, tekst, klassifisering: "treff", sitat: null, synonym: null, annonse_sitat: null };
}

describe("scoreDelta", () => {
  it("økning", () => {
    const delta = scoreDelta(58, 65);
    expect(delta.retning).toBe("opp");
    expect(delta.endringTekst).toBe("↑ 7 poeng");
    expect(delta.tekst).toBe("Forrige analyse 58 → Ny analyse 65, ↑ 7 poeng");
  });

  it("nedgang", () => {
    const delta = scoreDelta(65, 62);
    expect(delta.retning).toBe("ned");
    expect(delta.tekst).toBe("Forrige analyse 65 → Ny analyse 62, ↓ 3 poeng");
  });

  it("ingen endring", () => {
    const delta = scoreDelta(58, 58);
    expect(delta.retning).toBe("lik");
    expect(delta.tekst).toBe("Forrige analyse 58 → Ny analyse 58, Ingen endring i score");
  });

  it("ytterpunktene 0 og 100", () => {
    expect(scoreDelta(0, 100).endringTekst).toBe("↑ 100 poeng");
    expect(scoreDelta(100, 0).endringTekst).toBe("↓ 100 poeng");
    expect(scoreDelta(1, 2).endringTekst).toBe("↑ 1 poeng");
  });
});

describe("endredeLinjer", () => {
  const nokkelord = [ord(0, "regnskap"), ord(1, "budsjettering"), ord(2, "SQL")];

  it("slår opp teksten på indeks og bruker statusnavnene", () => {
    const linjer = endredeLinjer(
      {
        forrige_score: 58,
        ny_score: 66,
        endrede: [
          { indeks: 1, fra: "ikke_funnet", til: "treff" },
          { indeks: 2, fra: "treff", til: "delvis_treff" },
        ],
      },
      nokkelord,
    );
    expect(linjer.map((l) => l.tekst)).toEqual([
      "budsjettering: Ikke funnet → Treff",
      "SQL: Treff → Delvis treff",
    ]);
  });

  it("beholder rekkefølgen fra API-et og hopper over ukjent indeks", () => {
    const linjer = endredeLinjer(
      {
        forrige_score: 0,
        ny_score: 0,
        endrede: [
          { indeks: 2, fra: "ikke_funnet", til: "treff" },
          { indeks: 9, fra: "ikke_funnet", til: "treff" },
          { indeks: 0, fra: "delvis_treff", til: "ikke_funnet" },
        ],
      },
      nokkelord,
    );
    expect(linjer.map((l) => l.indeks)).toEqual([2, 0]);
    expect(linjer[1].tekst).toBe("regnskap: Delvis treff → Ikke funnet");
  });

  it("hopper over ukjente statusverdier i stedet for å kaste", () => {
    const endring = {
      forrige_score: 50,
      ny_score: 60,
      endrede: [
        { indeks: 0, fra: "ukjent", til: "treff" },
        { indeks: 1, fra: "ikke_funnet", til: "toString" },
        { indeks: 2, fra: "ikke_funnet", til: "treff" },
      ],
    } as unknown as Parameters<typeof endredeLinjer>[0];
    expect(endredeLinjer(endring, nokkelord).map((l) => l.tekst)).toEqual(["SQL: Ikke funnet → Treff"]);
  });

  it("tom liste gir ingen linjer", () => {
    expect(endredeLinjer({ forrige_score: 50, ny_score: 50, endrede: [] }, nokkelord)).toEqual([]);
  });
});

describe("nokkelordTekster", () => {
  it("gir tekstene i indeks-rekkefølge", () => {
    expect(nokkelordTekster({ nokkelord: [ord(2, "c"), ord(0, "a"), ord(1, "b")] })).toEqual(["a", "b", "c"]);
  });
});
