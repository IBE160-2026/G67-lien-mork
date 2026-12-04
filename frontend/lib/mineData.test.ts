import { describe, expect, it } from "vitest";
import { BEKREFT_CV, BEKREFT_KONTO, antallTekst, bekreftAnalyseTekst } from "./mineData";

describe("Mine data-tekstene (EXPERIENCE.md, Voice and Tone)", () => {
  it("bekreftelsene er ordrett som i EXPERIENCE.md", () => {
    expect(bekreftAnalyseTekst("Trainee økonomi")).toBe("Slette analysen «Trainee økonomi»? Det kan ikke angres.");
    expect(BEKREFT_CV).toBe("Slette CV-en og analysene som bruker den? Det kan ikke angres.");
    expect(BEKREFT_KONTO).toBe(
      "Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.",
    );
  });

  it("antallet bøyes", () => {
    expect(antallTekst(0, "CV", "CV-er")).toBe("0 CV-er");
    expect(antallTekst(1, "CV", "CV-er")).toBe("1 CV");
    expect(antallTekst(3, "analyse", "analyser")).toBe("3 analyser");
  });
});
