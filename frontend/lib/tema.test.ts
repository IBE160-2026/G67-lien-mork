import { describe, expect, it } from "vitest";
import { brukTema, lagreTema, lesTema, TEMA_NOKKEL, TEMA_SKRIPT } from "./tema";

function lager(start: Record<string, string> = {}) {
  const data = new Map(Object.entries(start));
  return {
    data,
    getItem: (k: string) => data.get(k) ?? null,
    setItem: (k: string, v: string) => void data.set(k, v),
    removeItem: (k: string) => void data.delete(k),
  };
}

const kasterAlltid = {
  getItem: () => {
    throw new Error("SecurityError");
  },
  setItem: () => {
    throw new Error("QuotaExceededError");
  },
  removeItem: () => {
    throw new Error("SecurityError");
  },
};

function rot() {
  const attributter = new Map<string, string>();
  return {
    attributter,
    setAttribute: (n: string, v: string) => void attributter.set(n, v),
    removeAttribute: (n: string) => void attributter.delete(n),
  };
}

describe("lesTema", () => {
  it("gir «enhet» når ingenting er lagret", () => {
    expect(lesTema(lager())).toBe("enhet");
  });

  it("leser lys og mørk", () => {
    expect(lesTema(lager({ [TEMA_NOKKEL]: "lys" }))).toBe("lys");
    expect(lesTema(lager({ [TEMA_NOKKEL]: "mork" }))).toBe("mork");
  });

  it("ignorerer ugyldige verdier", () => {
    expect(lesTema(lager({ [TEMA_NOKKEL]: "dark" }))).toBe("enhet");
    expect(lesTema(lager({ [TEMA_NOKKEL]: "enhet" }))).toBe("enhet");
  });

  it("tåler at lageret mangler eller kaster", () => {
    expect(lesTema(null)).toBe("enhet");
    expect(lesTema(kasterAlltid)).toBe("enhet");
  });
});

describe("lagreTema", () => {
  it("lagrer lys og mørk under én nøkkel", () => {
    const l = lager();
    lagreTema("mork", l);
    expect([...l.data]).toEqual([[TEMA_NOKKEL, "mork"]]);
    lagreTema("lys", l);
    expect([...l.data]).toEqual([[TEMA_NOKKEL, "lys"]]);
  });

  it("«Følg enheten» fjerner overstyringen", () => {
    const l = lager({ [TEMA_NOKKEL]: "mork" });
    lagreTema("enhet", l);
    expect(l.data.size).toBe(0);
  });

  it("tåler at lageret mangler eller kaster", () => {
    expect(() => lagreTema("lys", null)).not.toThrow();
    expect(() => lagreTema("lys", kasterAlltid)).not.toThrow();
    expect(() => lagreTema("enhet", kasterAlltid)).not.toThrow();
  });
});

describe("brukTema", () => {
  it("setter data-theme for lys og mørk og fjerner det for «enhet»", () => {
    const r = rot();
    brukTema("mork", r);
    expect(r.attributter.get("data-theme")).toBe("dark");
    brukTema("lys", r);
    expect(r.attributter.get("data-theme")).toBe("light");
    brukTema("enhet", r);
    expect(r.attributter.has("data-theme")).toBe(false);
  });
});

describe("TEMA_SKRIPT", () => {
  function kjor(l: unknown) {
    const r = rot();
    const vindu = { localStorage: l };
    new Function("window", "document", TEMA_SKRIPT)(vindu, { documentElement: r });
    return r.attributter.get("data-theme");
  }

  it("setter samme data-theme som brukTema før første opptegning", () => {
    expect(kjor(lager({ [TEMA_NOKKEL]: "mork" }))).toBe("dark");
    expect(kjor(lager({ [TEMA_NOKKEL]: "lys" }))).toBe("light");
  });

  it("lar data-theme være når ingenting gyldig er lagret", () => {
    expect(kjor(lager())).toBeUndefined();
    expect(kjor(lager({ [TEMA_NOKKEL]: "toString" }))).toBeUndefined();
  });

  it("kaster ikke når lageret kaster", () => {
    expect(() => kjor(kasterAlltid)).not.toThrow();
    expect(kjor(kasterAlltid)).toBeUndefined();
  });
});
