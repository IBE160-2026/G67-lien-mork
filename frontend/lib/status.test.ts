import { afterEach, describe, expect, it, vi } from "vitest";
import { hentStatus, modellNavn } from "./status";

const UTEN_PAUSE = { pauseMs: 0 };

function svar(kropp: unknown, status = 200) {
  return new Response(JSON.stringify(kropp), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("hentStatus", () => {
  it("bruker relativ sti og leser demomodus", async () => {
    const fetch = vi.fn(async () =>
      svar({ demomodus: true, prompt_versjon: "v1", modell: "claude-haiku-5-5" }),
    );
    vi.stubGlobal("fetch", fetch);
    expect(await hentStatus()).toEqual({ demomodus: true, modell: "claude-haiku-5-5" });
    expect(fetch).toHaveBeenCalledWith("/api/status", expect.anything());
  });

  it("leser demomodus: false", async () => {
    vi.stubGlobal("fetch", async () => svar({ demomodus: false }));
    expect(await hentStatus()).toEqual({ demomodus: false, modell: null });
  });

  it("gir null ved feilstatus", async () => {
    vi.stubGlobal("fetch", async () => svar({ feil: [] }, 500));
    expect(await hentStatus(undefined, UTEN_PAUSE)).toBeNull();
  });

  it("gir null når nettverket feiler", async () => {
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("Failed to fetch");
    });
    expect(await hentStatus(undefined, UTEN_PAUSE)).toBeNull();
  });

  it("gir null ved uventet svar", async () => {
    vi.stubGlobal("fetch", async () => svar({ demomodus: "ja" }));
    expect(await hentStatus()).toBeNull();
    vi.stubGlobal("fetch", async () => new Response("ikke json", { status: 200 }));
    expect(await hentStatus()).toBeNull();
  });
});

describe("modellNavn", () => {
  it("viser kjente modeller med visningsnavn", () => {
    expect(modellNavn("claude-haiku-5-5")).toBe("Claude Haiku 5.5");
  });

  it("lager et lesbart navn for ukjente modeller", () => {
    expect(modellNavn("claude-sonnet-5-1")).toBe("Claude Sonnet 5.1");
    expect(modellNavn("claude-opus-5")).toBe("Claude Opus 5");
  });
});
