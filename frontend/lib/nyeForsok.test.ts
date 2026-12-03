import { afterEach, describe, expect, it, vi } from "vitest";
import { hentTestpar } from "./api";
import { ANTALL_FORSOK, fetchMedNyeForsok, PAUSE_MS } from "./nyeForsok";
import { hentStatus } from "./status";

function json(kropp: unknown, status = 200) {
  return new Response(JSON.stringify(kropp), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const PAR = {
  id: "01-okonomi",
  fagfelt: "Økonomi",
  stillingstittel: "Trainee",
  sprak: "nb",
  cv: "cv",
  annonse: "annonse",
};

/** Feiler to ganger (nettverksfeil, så 500 fra videresendingen), lykkes på tredje. */
function feilerToGanger(ok: () => Response) {
  let n = 0;
  return vi.fn(async () => {
    n += 1;
    if (n === 1) throw new TypeError("Failed to fetch");
    if (n === 2) return new Response("Internal Server Error", { status: 500 });
    return ok();
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe("nye forsøk ved oppstart", () => {
  it("standard er 10 forsøk med 1 s mellom", () => {
    expect(ANTALL_FORSOK).toBe(10);
    expect(PAUSE_MS).toBe(1000);
  });

  it("hentStatus lykkes etter to feil, med 1 s pause mellom forsøkene", async () => {
    vi.useFakeTimers();
    const fetch = feilerToGanger(() => json({ demomodus: true }));
    vi.stubGlobal("fetch", fetch);
    const status = hentStatus();
    await vi.advanceTimersByTimeAsync(999);
    expect(fetch).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(1001);
    expect(await status).toEqual({ demomodus: true, modell: null });
    expect(fetch).toHaveBeenCalledTimes(3);
  });

  it("hentTestpar lykkes etter to feil", async () => {
    const fetch = feilerToGanger(() => json([PAR]));
    vi.stubGlobal("fetch", fetch);
    expect(await hentTestpar(undefined, { pauseMs: 0 })).toEqual({ ok: true, data: [PAR] });
    expect(fetch).toHaveBeenCalledTimes(3);
  });

  it("gir opp etter 10 forsøk", async () => {
    const fetch = vi.fn(async () => new Response("", { status: 503 }));
    vi.stubGlobal("fetch", fetch);
    expect(await hentStatus(undefined, { pauseMs: 0 })).toBeNull();
    expect(fetch).toHaveBeenCalledTimes(10);
  });

  it("4xx prøves ikke på nytt", async () => {
    const fetch = vi.fn(async () => json({ feil: [{ kode: "IKKE_FUNNET" }] }, 404));
    vi.stubGlobal("fetch", fetch);
    const svar = await fetchMedNyeForsok("/api/demo/testpar", {}, { pauseMs: 0 });
    expect(svar.status).toBe(404);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("avbrutt kall prøves ikke på nytt", async () => {
    vi.useFakeTimers();
    const avbryt = new AbortController();
    const fetch = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    vi.stubGlobal("fetch", fetch);
    const svar = fetchMedNyeForsok("/api/status", { signal: avbryt.signal });
    const forventet = expect(svar).rejects.toBeDefined();
    await vi.advanceTimersByTimeAsync(500);
    avbryt.abort();
    await forventet;
    await vi.advanceTimersByTimeAsync(5000);
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});
