import { afterEach, describe, expect, it, vi } from "vitest";
import {
  MAKS_PDF,
  hentAnalyser,
  hentGap,
  hentLagretAnalyse,
  hentLagretCv,
  hentMineData,
  hentTestpar,
  lagreAnalyse,
  lagreForesporsel,
  oppdaterAnalyse,
  postAnalyse,
  postForbedre,
  postPdf,
  sjekkPdf,
  slettAnalyse,
  slettCv,
  slettKonto,
  type AnalyseResultat,
  type ForbedreSvar,
} from "./api";

const INTERN = [{ kode: "INTERN_FEIL", felt: null, detaljer: null }];

function json(kropp: unknown, status = 200) {
  return new Response(JSON.stringify(kropp), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const RESULTAT = {
  cv: "cv",
  annonse: "annonse",
  sprak: "nb",
  stillingstittel: "Trainee",
  nokkelord: [],
  score: 58,
  fordeling: { treff: 7, delvis_treff: 1, ikke_funnet: 5 },
  gap: [],
  merknader: [],
  nokkelord_token: "t",
  nokkelord_gjenbrukt: false,
  trinn2_tilgjengelig: false,
  endring: null,
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("postAnalyse", () => {
  it("poster til relativ sti med cv og annonse som JSON", async () => {
    const fetch = vi.fn(async () => json(RESULTAT));
    vi.stubGlobal("fetch", fetch);
    expect(await postAnalyse({ cv: "cv", annonse: "annonse" })).toEqual({ ok: true, data: RESULTAT });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/analyse");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ cv: "cv", annonse: "annonse" });
    expect((init.headers as Record<string, string>)["Content-Type"]).toBe("application/json");
  });

  it("gir feilene fra feilkontrakten videre", async () => {
    vi.stubGlobal("fetch", async () =>
      json({ feil: [{ kode: "BARE_TESTPAR", felt: "annonse", detaljer: null }] }, 422),
    );
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({
      ok: false,
      feil: [{ kode: "BARE_TESTPAR", felt: "annonse", detaljer: null }],
    });
  });

  it("gjør HTML-feilside til INTERN_FEIL", async () => {
    vi.stubGlobal(
      "fetch",
      async () => new Response("<html>500 Internal Server Error</html>", { status: 500 }),
    );
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({ ok: false, feil: INTERN });
  });

  it("gjør ukjent feilkode til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => json({ feil: [{ kode: "NOE_NYTT" }] }, 400));
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({ ok: false, feil: INTERN });
  });

  it("gjør nettverksfeil til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("Failed to fetch");
    });
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({ ok: false, feil: INTERN });
  });

  it("gjør 200 med uventet kropp til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => json({ score: "høy" }));
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({ ok: false, feil: INTERN });
    vi.stubGlobal("fetch", async () => new Response("ikke json", { status: 200 }));
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({ ok: false, feil: INTERN });
  });

  it("gjør 200 uten fordeling til INTERN_FEIL", async () => {
    const { fordeling: _utelatt, ...utenFordeling } = RESULTAT;
    void _utelatt;
    vi.stubGlobal("fetch", async () => json(utenFordeling));
    expect(await postAnalyse({ cv: "c", annonse: "a" })).toEqual({ ok: false, feil: INTERN });
  });
});

describe("hentTestpar", () => {
  const PAR = {
    id: "01-okonomi",
    fagfelt: "Økonomi",
    stillingstittel: "Trainee",
    sprak: "nb",
    cv: "cv",
    annonse: "annonse",
  };

  it("henter fra relativ sti", async () => {
    const fetch = vi.fn(async () => json([PAR]));
    vi.stubGlobal("fetch", fetch);
    expect(await hentTestpar()).toEqual({ ok: true, data: [PAR] });
    expect(fetch).toHaveBeenCalledWith("/api/demo/testpar", expect.anything());
  });

  it("gir IKKE_FUNNET utenfor demomodus videre", async () => {
    vi.stubGlobal("fetch", async () =>
      json({ feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }] }, 404),
    );
    expect(await hentTestpar()).toEqual({
      ok: false,
      feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }],
    });
  });

  it("gjør uventet liste til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => json([{ ...PAR, sprak: "de" }]));
    expect(await hentTestpar()).toEqual({ ok: false, feil: INTERN });
  });
});

describe("postPdf", () => {
  const PDF_UGYLDIG = [{ kode: "PDF_UGYLDIG", felt: "pdf", detaljer: null }];
  const pdf = (navn = "cv.pdf", type = "application/pdf", innhold: BlobPart = "%PDF-1.4") =>
    new File([innhold], navn, { type });

  it("poster filen som FormData i feltet «fil» til relativ sti", async () => {
    const fetch = vi.fn(async () => json({ cv: "Ingrid Solberg" }));
    vi.stubGlobal("fetch", fetch);
    const fil = pdf();
    expect(await postPdf(fil)).toEqual({ ok: true, data: { cv: "Ingrid Solberg" } });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/cv/pdf");
    expect(init.method).toBe("POST");
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.body as FormData).get("fil")).toBeInstanceOf(File);
    expect(((init.body as FormData).get("fil") as File).name).toBe("cv.pdf");
    // Nettleseren setter Content-Type med multipart-grensen selv.
    expect((init.headers as Record<string, string>)["Content-Type"]).toBeUndefined();
  });

  it("gir PDF_UGYLDIG og PDF_UTEN_TEKST fra tjeneren videre", async () => {
    vi.stubGlobal("fetch", async () => json({ feil: PDF_UGYLDIG }, 400));
    expect(await postPdf(pdf())).toEqual({ ok: false, feil: PDF_UGYLDIG });
    const utenTekst = [{ kode: "PDF_UTEN_TEKST", felt: "pdf", detaljer: null }];
    vi.stubGlobal("fetch", async () => json({ feil: utenTekst }, 422));
    expect(await postPdf(pdf())).toEqual({ ok: false, feil: utenTekst });
  });

  it("stopper filer som ikke er PDF eller er over 5 MB uten kall", async () => {
    const fetch = vi.fn(async () => json({ cv: "x" }));
    vi.stubGlobal("fetch", fetch);
    expect(await postPdf(pdf("cv.txt", "text/plain"))).toEqual({ ok: false, feil: PDF_UGYLDIG });
    expect(await postPdf(pdf("cv.docx", ""))).toEqual({ ok: false, feil: PDF_UGYLDIG });
    const stor = pdf("cv.pdf", "application/pdf", new Uint8Array(MAKS_PDF + 1));
    expect(await postPdf(stor)).toEqual({ ok: false, feil: PDF_UGYLDIG });
    expect(fetch).not.toHaveBeenCalled();
  });

  it("slipper gjennom akkurat 5 MB og PDF uten filtype", () => {
    expect(sjekkPdf(pdf("cv.pdf", "application/pdf", new Uint8Array(MAKS_PDF)))).toBeNull();
    expect(sjekkPdf(pdf("CV.PDF", ""))).toBeNull();
    expect(sjekkPdf(pdf("cv.pdf", "application/x-pdf"))).toBeNull();
    expect(sjekkPdf(pdf("cv.pdf", "application/acrobat"))).toBeNull();
  });

  it("gjør nettverksfeil, HTML-feil og uventet kropp til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("Failed to fetch");
    });
    expect(await postPdf(pdf())).toEqual({ ok: false, feil: INTERN });
    vi.stubGlobal("fetch", async () => new Response("<html>413</html>", { status: 413 }));
    expect(await postPdf(pdf())).toEqual({ ok: false, feil: INTERN });
    vi.stubGlobal("fetch", async () => json({ cv: 42 }));
    expect(await postPdf(pdf())).toEqual({ ok: false, feil: INTERN });
  });
});

describe("postForbedre", () => {
  const FORESPORSEL = {
    cv: "cv",
    annonse: "annonse",
    nokkelord: ["Excel"],
    nokkelord_token: "t",
    skrivemodus: "foresla" as const,
  };
  const SVAR = {
    skrivemodus: "foresla",
    sprak: "nb",
    forslag: [],
    sporsmal: [],
    brevdisposisjon: { innledning: [], motivasjon: [], relevant_erfaring: [], avslutning: [] },
    omskrivinger: [],
    brevutkast: null,
  };

  it("poster forespørselen til relativ sti og gir svaret", async () => {
    const fetch = vi.fn(async () => json(SVAR));
    vi.stubGlobal("fetch", fetch);
    expect(await postForbedre(FORESPORSEL)).toEqual({ ok: true, data: SVAR });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/forbedre");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual(FORESPORSEL);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("gir feilene fra feilkontrakten videre", async () => {
    vi.stubGlobal("fetch", async () =>
      json({ feil: [{ kode: "SITATKONTROLL_FEILET", felt: null, detaljer: null }] }, 502),
    );
    expect(await postForbedre(FORESPORSEL)).toEqual({
      ok: false,
      feil: [{ kode: "SITATKONTROLL_FEILET", felt: null, detaljer: null }],
    });
  });

  it("gjør et svar uten forventet form til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", async () => json({ ...SVAR, brevdisposisjon: null }));
    expect(await postForbedre(FORESPORSEL)).toEqual({ ok: false, feil: INTERN });
    vi.stubGlobal("fetch", async () => json({ ...SVAR, forslag: "ingen" }));
    expect(await postForbedre(FORESPORSEL)).toEqual({ ok: false, feil: INTERN });
  });
});

describe("lagreAnalyse og oppdaterAnalyse (FR-19, AD-19)", () => {
  const RES = { ...RESULTAT, sprak: "nb" } as AnalyseResultat;
  const trinn2 = {
    skrivemodus: "foresla",
    sprak: "nb",
    forslag: [],
    sporsmal: [],
    brevdisposisjon: { innledning: [], motivasjon: [], relevant_erfaring: [], avslutning: [] },
    omskrivinger: [],
    brevutkast: null,
  } as ForbedreSvar;

  it("bygger forespørselen bare av økten, uten score eller klassifisering", () => {
    const resultat: AnalyseResultat = {
      ...RES,
      nokkelord: [
        { indeks: 0, tekst: "regnskap", klassifisering: "treff", sitat: null, synonym: null, annonse_sitat: null },
      ],
    };
    expect(lagreForesporsel("Trainee", resultat, null)).toEqual({
      navn: "Trainee",
      cv: "cv",
      annonse: "annonse",
      nokkelord: ["regnskap"],
      nokkelord_token: "t",
    });
    expect(lagreForesporsel("Trainee", resultat, trinn2).trinn2).toBe(trinn2);
    expect(lagreForesporsel("Trainee", resultat, null, "cv-1").lagret_cv_id).toBe("cv-1");
  });

  it("poster ny analyse og putter på nytt med id-en", async () => {
    const lagret = { id: "a-1", navn: "Trainee", lagret_cv_id: "cv-1" };
    const fetch = vi.fn(async () => json(lagret, 201));
    vi.stubGlobal("fetch", fetch);
    const body = lagreForesporsel("Trainee", RES, null);
    expect(await lagreAnalyse(body)).toEqual({ ok: true, data: lagret });
    expect(await oppdaterAnalyse("a/1", body)).toEqual({ ok: true, data: lagret });
    const [[sti1, init1], [sti2, init2]] = fetch.mock.calls as unknown as [string, RequestInit][];
    expect([sti1, init1.method]).toEqual(["/api/analyser", "POST"]);
    expect([sti2, init2.method]).toEqual(["/api/analyser/a%2F1", "PUT"]);
    expect(JSON.parse(init1.body as string)).toEqual(body);
  });

  it("gir feilene fra kontrakten, og INTERN_FEIL for svar utenfor den", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => json({ feil: [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }] }, 401)),
    );
    expect(await lagreAnalyse(lagreForesporsel("x", RES, null))).toEqual({
      ok: false,
      feil: [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }],
    });
    vi.stubGlobal("fetch", vi.fn(async () => json({ id: 1 })));
    expect(await lagreAnalyse(lagreForesporsel("x", RES, null))).toEqual({ ok: false, feil: INTERN });
  });
});

describe("historikk", () => {
  const RAD = {
    id: "a-1",
    navn: "Trainee",
    score: 58,
    sprak: "nb",
    opprettet: "2026-12-03T12:00:00+00:00",
    lagret_cv_id: "cv-1",
  };

  it("henter listen, øyeblikksbildet og CV-en med GET", async () => {
    const bilde = { id: "a-1", navn: "Trainee", sprak: "nb", opprettet: RAD.opprettet, resultat: RESULTAT, trinn2: null, lagret_cv_id: "cv-1" };
    const cv = { id: "cv/1", sprak: "nb", opprettet: RAD.opprettet, cv: "CV" };
    const fetch = vi.fn(async (sti: string) =>
      json(sti === "/api/analyser" ? [RAD] : sti.startsWith("/api/analyser/") ? bilde : cv),
    );
    vi.stubGlobal("fetch", fetch);
    expect(await hentAnalyser()).toEqual({ ok: true, data: [RAD] });
    expect(await hentLagretAnalyse("a-1")).toEqual({ ok: true, data: bilde });
    expect(await hentLagretCv("cv/1")).toEqual({ ok: true, data: cv });
    const kall = fetch.mock.calls as unknown as [string, RequestInit][];
    expect(kall.map(([sti]) => sti)).toEqual(["/api/analyser", "/api/analyser/a-1", "/api/cver/cv%2F1"]);
    expect(kall.every(([, init]) => init.method === undefined)).toBe(true);
  });

  it("gjør svar utenfor kontrakten til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json([{ ...RAD, score: "58" }])));
    expect(await hentAnalyser()).toEqual({ ok: false, feil: INTERN });
    vi.stubGlobal("fetch", vi.fn(async () => json({ id: "a-1", resultat: {} })));
    expect(await hentLagretAnalyse("a-1")).toEqual({ ok: false, feil: INTERN });
    vi.stubGlobal("fetch", vi.fn(async () => json({ id: "cv-1", sprak: "de", opprettet: "x", cv: "CV" })));
    expect(await hentLagretCv("cv-1")).toEqual({ ok: false, feil: INTERN });
  });

  it("gir IKKE_FUNNET videre", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json({ feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }] }, 404)));
    expect(await hentLagretCv("x")).toEqual({ ok: false, feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }] });
  });
});

describe("hentGap (FR-21)", () => {
  const GAP = { gap: [{ tekst: "SQL", sprak: "nb", antall: 3, av: 5 }] };

  it("henter tilbakevendende gap med GET fra relativ sti", async () => {
    const fetch = vi.fn(async () => json(GAP));
    vi.stubGlobal("fetch", fetch);
    expect(await hentGap()).toEqual({ ok: true, data: GAP });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/gap");
    expect(init.method).toBeUndefined();
  });

  it("gjør svar utenfor kontrakten til INTERN_FEIL", async () => {
    for (const kropp of [[], { gap: [{ tekst: "SQL", sprak: "de", antall: 3, av: 5 }] }, { gap: [{ tekst: "SQL", sprak: "nb", antall: "3", av: 5 }] }]) {
      vi.stubGlobal("fetch", vi.fn(async () => json(kropp)));
      expect(await hentGap()).toEqual({ ok: false, feil: INTERN });
    }
  });

  it("gir IKKE_INNLOGGET videre", async () => {
    const feil = [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }];
    vi.stubGlobal("fetch", vi.fn(async () => json({ feil }, 401)));
    expect(await hentGap()).toEqual({ ok: false, feil });
  });
});

describe("Mine data (FR-22, FR-23)", () => {
  const MINE_DATA = {
    konto: { epost: "a@eksempel.no", samtykke_tid: "2026-12-03T12:00:00+00:00", opprettet: "2026-12-03T12:00:00+00:00" },
    cver: [{ id: "cv-1", sprak: "nb", opprettet: "2026-12-03T12:00:00+00:00", utdrag: "Ingrid Hansen" }],
    analyser: [
      { id: "a-1", navn: "Trainee", score: 58, sprak: "nb", opprettet: "2026-12-03T12:00:00+00:00", lagret_cv_id: "cv-1" },
    ],
  };

  it("henter Mine data med GET fra relativ sti", async () => {
    const fetch = vi.fn(async () => json(MINE_DATA));
    vi.stubGlobal("fetch", fetch);
    expect(await hentMineData()).toEqual({ ok: true, data: MINE_DATA });
    const [sti, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(sti).toBe("/api/mine-data");
    expect(init.method).toBeUndefined();
  });

  it("gjør svar utenfor kontrakten til INTERN_FEIL", async () => {
    for (const kropp of [
      {},
      { ...MINE_DATA, konto: { epost: "a" } },
      { ...MINE_DATA, cver: [{ id: "cv-1", sprak: "nb", opprettet: "x" }] },
      { ...MINE_DATA, analyser: [{ ...MINE_DATA.analyser[0], score: "58" }] },
    ]) {
      vi.stubGlobal("fetch", vi.fn(async () => json(kropp)));
      expect(await hentMineData()).toEqual({ ok: false, feil: INTERN });
    }
  });

  it("behandler 204 uten kropp som ok ved sletting, med DELETE og riktig sti", async () => {
    const fetch = vi.fn(async () => new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetch);
    expect(await slettAnalyse("a/1")).toEqual({ ok: true, data: null });
    expect(await slettCv("cv-1")).toEqual({ ok: true, data: null });
    expect(await slettKonto()).toEqual({ ok: true, data: null });
    const kall = fetch.mock.calls as unknown as [string, RequestInit][];
    expect(kall.map(([sti]) => sti)).toEqual(["/api/analyser/a%2F1", "/api/cver/cv-1", "/api/konto"]);
    expect(kall.every(([, init]) => init.method === "DELETE")).toBe(true);
  });

  it("gir IKKE_FUNNET og IKKE_INNLOGGET videre", async () => {
    const ikkeFunnet = [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }];
    vi.stubGlobal("fetch", vi.fn(async () => json({ feil: ikkeFunnet }, 404)));
    expect(await slettAnalyse("x")).toEqual({ ok: false, feil: ikkeFunnet });
    expect(await slettCv("x")).toEqual({ ok: false, feil: ikkeFunnet });
    const ikkeInnlogget = [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }];
    vi.stubGlobal("fetch", vi.fn(async () => json({ feil: ikkeInnlogget }, 401)));
    expect(await slettKonto()).toEqual({ ok: false, feil: ikkeInnlogget });
    expect(await hentMineData()).toEqual({ ok: false, feil: ikkeInnlogget });
  });

  it("gjør et 200-svar med kropp på sletting til INTERN_FEIL", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json({ ok: true })));
    expect(await slettKonto()).toEqual({ ok: false, feil: INTERN });
  });
});
