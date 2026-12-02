import { describe, expect, it } from "vitest";
import { MIN_DELVIS, ringSegmenter } from "./ring";

describe("ringSegmenter", () => {
  it("Økonomi: 58 med 7/1/5 gir Treff 7/13 og Delvis treff opp til 58 %", () => {
    const { treff, delvis } = ringSegmenter(58, { treff: 7, delvis_treff: 1, ikke_funnet: 5 });
    expect(treff).toBeCloseTo(7 / 13, 10);
    expect(treff + delvis).toBeCloseTo(0.58, 10);
  });

  it("uten Delvis treff er Treff hele den fylte delen (ingen flik fra avrunding)", () => {
    // 7 av 13 er 53,8 %, scoren er rundet til 54.
    expect(ringSegmenter(54, { treff: 7, delvis_treff: 0, ikke_funnet: 6 })).toEqual({
      treff: 0.54,
      delvis: 0,
    });
  });

  it("alle Treff fyller ringen", () => {
    expect(ringSegmenter(100, { treff: 12, delvis_treff: 0, ikke_funnet: 0 })).toEqual({
      treff: 1,
      delvis: 0,
    });
  });

  it("null gir ingen segmenter", () => {
    expect(ringSegmenter(0, { treff: 0, delvis_treff: 0, ikke_funnet: 12 })).toEqual({
      treff: 0,
      delvis: 0,
    });
    expect(ringSegmenter(0, { treff: 0, delvis_treff: 0, ikke_funnet: 0 })).toEqual({
      treff: 0,
      delvis: 0,
    });
  });

  it("Delvis treff blir aldri borte, Treff kortes inn", () => {
    // Treff-andelen er 70 %, og bare 1 % er igjen opp til scoren 71.
    const { treff, delvis } = ringSegmenter(71, { treff: 14, delvis_treff: 1, ikke_funnet: 5 });
    expect(delvis).toBeCloseTo(MIN_DELVIS, 10);
    expect(treff + delvis).toBeCloseTo(0.71, 10);
    // Bare Delvis treff og score 0.
    expect(ringSegmenter(0, { treff: 0, delvis_treff: 1, ikke_funnet: 199 }).delvis).toBe(MIN_DELVIS);
  });

  it("scoren holdes innenfor 0–100", () => {
    expect(ringSegmenter(140, { treff: 3, delvis_treff: 0, ikke_funnet: 0 }).treff).toBe(1);
    expect(ringSegmenter(-5, { treff: 3, delvis_treff: 0, ikke_funnet: 1 }).treff).toBe(0);
  });
});
