import { afterEach, describe, expect, it, vi } from "vitest";
import { MEG_PAUSE_MS, hentInnlogget } from "./KontoKontekst";
import { etterRegistrering, hentMeg, loggInn, loggInnSti, loggUt, registrerSti, tryggNeste } from "./konto";

function json(kropp: unknown, status = 200) {
  return new Response(JSON.stringify(kropp), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const KONTO = { konto: { id: "11111111-1111-4111-8111-111111111111", epost: "ingrid@eksempel.no" } };

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("tryggNeste", () => {
  it.each([
    ["/resultat", "/resultat"],
    ["/forbedre?x=1#topp", "/forbedre?x=1#topp"],
    ["/", "/"],
  ])("godtar stien %s", (inn, ut) => {
    expect(tryggNeste(inn)).toBe(ut);
  });

  it.each([
    null,
    undefined,
    "",
    "resultat",
    "https://ond.example/resultat",
    "//ond.example/resultat",
    "/\\ond.example",
    "\\\\ond.example",
    "javascript:alert(1)",
    "/re\nsultat",
    "/logg-inn",
    "/logg-inn/",
    "/registrer?neste=/resultat",
    "/logg%2Dinn",
    "/%72egistrer",
    "/%E0%A4%A",
  ])("gir «/» for %j", (inn) => {
    expect(tryggNeste(inn)).toBe("/");
  });
});

describe("stiene med neste", () => {
  it("Logg inn tar med siden studenten står på, men ikke Analyse eller kontosidene", () => {
    expect(loggInnSti("/resultat")).toBe("/logg-inn?neste=%2Fresultat");
    expect(loggInnSti("/")).toBe("/logg-inn");
    expect(loggInnSti("/logg-inn")).toBe("/logg-inn");
    expect(loggInnSti("/registrer")).toBe("/logg-inn");
    expect(loggInnSti("https://ond.example")).toBe("/logg-inn");
  });

  it("Registrer og bekreftelsen tar neste videre", () => {
    expect(registrerSti("/resultat")).toBe("/registrer?neste=%2Fresultat");
    expect(registrerSti(null)).toBe("/registrer");
    expect(etterRegistrering("/resultat")).toBe("/logg-inn?ny=1&neste=%2Fresultat");
    expect(etterRegistrering(null)).toBe("/logg-inn?ny=1");
  });
});

describe("hentMeg", () => {
  it("gir e-posten når studenten er innlogget", async () => {
    const fetch = vi.fn(async () => json(KONTO));
    vi.stubGlobal("fetch", fetch);
    expect(await hentMeg()).toEqual({ ok: true, data: { epost: "ingrid@eksempel.no" } });
    expect((fetch.mock.calls[0] as unknown as [string])[0]).toBe("/api/konto/meg");
  });

  it("gir IKKE_INNLOGGET uten nye forsøk", async () => {
    const fetch = vi.fn(async () => json({ feil: [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }] }, 401));
    vi.stubGlobal("fetch", fetch);
    expect(await hentMeg()).toEqual({
      ok: false,
      feil: [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }],
    });
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("prøver på nytt ved 502 og gir kontoen etter to kall", async () => {
    vi.useFakeTimers();
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(json({ feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] }, 502))
      .mockResolvedValueOnce(json(KONTO));
    vi.stubGlobal("fetch", fetch);
    const svar = hentMeg();
    await vi.advanceTimersByTimeAsync(1000);
    expect(await svar).toEqual({ ok: true, data: { epost: "ingrid@eksempel.no" } });
    expect(fetch).toHaveBeenCalledTimes(2);
  });
});

describe("hentInnlogget", () => {
  it("bare IKKE_INNLOGGET betyr utlogget, uten nytt forsøk", async () => {
    const fetch = vi.fn(async () => json({ feil: [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }] }, 401));
    vi.stubGlobal("fetch", fetch);
    expect(await hentInnlogget(new AbortController().signal)).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("andre feil prøves én gang til etter en pause", async () => {
    vi.useFakeTimers();
    const fetch = vi.fn().mockResolvedValueOnce(json({ uventet: true })).mockResolvedValueOnce(json(KONTO));
    vi.stubGlobal("fetch", fetch);
    const svar = hentInnlogget(new AbortController().signal);
    await vi.advanceTimersByTimeAsync(MEG_PAUSE_MS);
    expect(await svar).toEqual({ epost: "ingrid@eksempel.no" });
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it("feiler begge forsøkene, er svaret ukjent (ikke utlogget)", async () => {
    vi.useFakeTimers();
    const fetch = vi.fn(async () => json({ uventet: true }));
    vi.stubGlobal("fetch", fetch);
    const svar = hentInnlogget(new AbortController().signal);
    await vi.advanceTimersByTimeAsync(MEG_PAUSE_MS);
    expect(await svar).toBeUndefined();
    expect(fetch).toHaveBeenCalledTimes(2);
  });
});

describe("loggInn", () => {
  it("poster e-post og passord til relativ sti", async () => {
    const fetch = vi.fn(async () => json(KONTO));
    vi.stubGlobal("fetch", fetch);
    expect(await loggInn({ epost: "ingrid@eksempel.no", passord: "hemmelig" })).toEqual({
      ok: true,
      data: { epost: "ingrid@eksempel.no" },
    });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/konto/logg-inn");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ epost: "ingrid@eksempel.no", passord: "hemmelig" });
  });

  it("gir FEIL_INNLOGGING videre", async () => {
    vi.stubGlobal("fetch", async () =>
      json({ feil: [{ kode: "FEIL_INNLOGGING", felt: null, detaljer: null }] }, 401),
    );
    expect(await loggInn({ epost: "a@b.no", passord: "x" })).toEqual({
      ok: false,
      feil: [{ kode: "FEIL_INNLOGGING", felt: null, detaljer: null }],
    });
  });

  it("svar uten konto blir INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => json({ token: "x" }));
    expect(await loggInn({ epost: "a@b.no", passord: "x" })).toEqual({
      ok: false,
      feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }],
    });
  });
});

describe("loggUt", () => {
  it("poster og godtar 204 uten kropp", async () => {
    const fetch = vi.fn(async () => new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetch);
    expect(await loggUt()).toEqual({ ok: true, data: null });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/konto/logg-ut");
    expect(init.method).toBe("POST");
  });

  it("nettverksfeil blir INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("nett");
    });
    expect(await loggUt()).toEqual({ ok: false, feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] });
  });
});
