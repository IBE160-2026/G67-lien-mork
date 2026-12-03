// API-klienten for analysen (AD-2: relative stier, bare fra klientkomponenter).
// Typene kommer bare fra de genererte API-typene (AD-16). Alt som ikke er et
// gyldig svar eller en feil etter feilkontrakten, blir INTERN_FEIL (tolkFeilsvar).
import type { components } from "./api-typer";
import { tolkFeilsvar, type Feil } from "./meldinger";
import { fetchMedNyeForsok, type ForsokValg } from "./nyeForsok";

export type AnalyseForesporsel = components["schemas"]["AnalyseForesporsel"];
export type AnalyseResultat = components["schemas"]["AnalyseResultat"];
export type TestparSvar = components["schemas"]["TestparSvar"];
export type NokkelordResultat = components["schemas"]["NokkelordResultat"];
export type Klassifisering = NokkelordResultat["klassifisering"];
export type Sitat = components["schemas"]["Sitat"];
export type Fordeling = components["schemas"]["Fordeling"];

/** Svaret fra et API-kall: enten data eller tolkede feil (aldri begge). */
export type ApiSvar<T> = { ok: true; data: T } | { ok: false; feil: Feil[] };

function erObjekt(verdi: unknown): verdi is Record<string, unknown> {
  return typeof verdi === "object" && verdi !== null && !Array.isArray(verdi);
}

const intern = (): ApiSvar<never> => ({ ok: false, feil: tolkFeilsvar(null) });

async function lesJson(svar: Response): Promise<unknown> {
  try {
    return await svar.json();
  } catch {
    return null;
  }
}

async function kall<T>(
  sti: string,
  init: RequestInit,
  gyldig: (kropp: unknown) => kropp is T,
  nyeForsok?: ForsokValg,
): Promise<ApiSvar<T>> {
  let svar: Response;
  const fullInit = { ...init, headers: { Accept: "application/json", ...init.headers } };
  try {
    // Nye forsøk bare for lesekall som ber om det (aldri for analysen).
    svar = nyeForsok ? await fetchMedNyeForsok(sti, fullInit, nyeForsok) : await fetch(sti, fullInit);
  } catch {
    // Nettverksfeil (eller avbrutt kall): utenfor feilkontrakten.
    return intern();
  }
  const kropp = await lesJson(svar);
  if (svar.ok) {
    return gyldig(kropp) ? { ok: true, data: kropp } : intern();
  }
  return { ok: false, feil: tolkFeilsvar(kropp) };
}

function erAnalyseResultat(kropp: unknown): kropp is AnalyseResultat {
  return (
    erObjekt(kropp) &&
    typeof kropp.score === "number" &&
    typeof kropp.cv === "string" &&
    typeof kropp.annonse === "string" &&
    typeof kropp.stillingstittel === "string" &&
    (kropp.sprak === "nb" || kropp.sprak === "en") &&
    typeof kropp.nokkelord_token === "string" &&
    Array.isArray(kropp.nokkelord) &&
    erObjekt(kropp.fordeling) &&
    Array.isArray(kropp.gap) &&
    Array.isArray(kropp.merknader) &&
    typeof kropp.nokkelord_gjenbrukt === "boolean" &&
    typeof kropp.trinn2_tilgjengelig === "boolean"
  );
}

function erTestparListe(kropp: unknown): kropp is TestparSvar[] {
  return (
    Array.isArray(kropp) &&
    kropp.every(
      (par) =>
        erObjekt(par) &&
        typeof par.id === "string" &&
        typeof par.fagfelt === "string" &&
        typeof par.stillingstittel === "string" &&
        (par.sprak === "nb" || par.sprak === "en") &&
        typeof par.cv === "string" &&
        typeof par.annonse === "string",
    )
  );
}

/** `POST /api/analyse`. Brukes likt i demomodus og normal modus (ingen `testpar_id`). */
export function postAnalyse(
  body: AnalyseForesporsel,
  signal?: AbortSignal,
): Promise<ApiSvar<AnalyseResultat>> {
  return kall(
    "/api/analyse",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    },
    erAnalyseResultat,
  );
}

/**
 * `GET /api/demo/testpar`: de fem testparene i demomodus. Nettverksfeil og 5xx prøves
 * på nytt (backend kan starte etter frontend).
 */
export function hentTestpar(
  signal?: AbortSignal,
  nyeForsok: ForsokValg = {},
): Promise<ApiSvar<TestparSvar[]>> {
  return kall("/api/demo/testpar", { signal }, erTestparListe, nyeForsok);
}
