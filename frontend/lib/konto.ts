// Konto (FR-17, FR-18, AD-13): tekster, stier og kallene for innlogging.
// Tokenet ligger i en httpOnly-cookie som nettleseren sender selv; frontend ser det
// aldri og spør `GET /api/konto/meg` om hvem som er innlogget. Ingen nettleserlagring.
import { erKontoSvar, kall, type ApiSvar } from "./api";
import type { components } from "./api-typer";
import { LOGG_INN_STI, REGISTRER_STI } from "./stier";

export const SAMTYKKE_OVERSKRIFT = "Dette lagrer vi";
export const SAMTYKKE_TEKST =
  "CV-er, stillingsannonser og resultater lagres kryptert, til du selv sletter dem. " +
  "Når du ber om forslag, sendes teksten til språkmodellen. " +
  "Du kan se alt som er lagret og slette det når som helst.";
export const SAMTYKKE_AVKRYSNING = "Jeg har lest dette og samtykker.";

/** Bekreftelsen på Logg inn etter registrering. */
export const KONTO_OPPRETTET = "Kontoen er opprettet. Logg inn.";

/** Parameteret som ber Logg inn vise bekreftelsen (ingen nettleserlagring, AD-9). */
export const NY_KONTO_PARAMETER = "ny";

/** Parameteret med siden studenten skal tilbake til etter innlogging. */
export const NESTE_PARAMETER = "neste";

/** Stien til Logg inn etter vellykket registrering. */
export const ETTER_REGISTRERING = `${LOGG_INN_STI}?${NY_KONTO_PARAMETER}=1`;

export type InnloggingForesporsel = components["schemas"]["InnloggingForesporsel"];
export type KontoUt = components["schemas"]["KontoUt"];

/** Den innloggede kontoen slik frontend kjenner den. */
export interface InnloggetKonto {
  epost: string;
}

const KONTOSIDER: readonly string[] = [LOGG_INN_STI, REGISTRER_STI];
const OPPHAV = "http://seksti-sju.invalid";

/**
 * Målet etter innlogging fra `?neste=`: bare en sti på samme nettsted («/resultat»),
 * aldri en full adresse, «//vert», omvendt skråstrek eller kontosidene selv. Alt annet gir «/».
 */
export function tryggNeste(verdi: string | null | undefined): string {
  if (typeof verdi !== "string" || !verdi.startsWith("/") || verdi.startsWith("//")) return "/";
  // Omvendt skråstrek og kontrolltegn tolkes ulikt av nettlesere; avvises.
  if (verdi.includes("\\") || [...verdi].some((tegn) => tegn.charCodeAt(0) < 0x20 || tegn.charCodeAt(0) === 0x7f)) {
    return "/";
  }
  let url: URL;
  try {
    url = new URL(verdi, OPPHAV);
  } catch {
    return "/";
  }
  if (url.origin !== OPPHAV) return "/";
  // Dekodes før sjekken, så «/logg%2Dinn» også regnes som en kontoside.
  let dekodet: string;
  try {
    dekodet = decodeURIComponent(url.pathname);
  } catch {
    return "/";
  }
  const sti = dekodet.replace(/\/+$/, "") || "/";
  if (KONTOSIDER.includes(sti)) return "/";
  return url.pathname + url.search + url.hash;
}

/** Siden studenten står på, med søk og anker (bare i nettleseren; «/» ellers). */
export function naavaerendeSti(): string {
  if (typeof window === "undefined") return "/";
  const { pathname, search, hash } = window.location;
  return pathname + search + hash;
}

/** Et vanlig venstreklikk uten tastene som åpner lenken i ny fane eller nytt vindu. */
export function vanligKlikk(e: {
  button: number;
  metaKey: boolean;
  ctrlKey: boolean;
  shiftKey: boolean;
  altKey: boolean;
}): boolean {
  return e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey;
}

/** Lenken til Logg inn fra siden `fra`: med `?neste=` når studenten skal tilbake dit. */
export function loggInnSti(fra: string | null | undefined): string {
  const neste = tryggNeste(fra);
  return neste === "/" ? LOGG_INN_STI : `${LOGG_INN_STI}?${NESTE_PARAMETER}=${encodeURIComponent(neste)}`;
}

/** Lenken til Registrer som tar `neste` med seg videre. */
export function registrerSti(neste: string | null | undefined): string {
  const maal = tryggNeste(neste);
  return maal === "/" ? REGISTRER_STI : `${REGISTRER_STI}?${NESTE_PARAMETER}=${encodeURIComponent(maal)}`;
}

/** Logg inn etter registrering, med bekreftelsen og eventuelt `neste`. */
export function etterRegistrering(neste: string | null | undefined): string {
  const maal = tryggNeste(neste);
  return maal === "/" ? ETTER_REGISTRERING : `${ETTER_REGISTRERING}&${NESTE_PARAMETER}=${encodeURIComponent(maal)}`;
}

const tilKonto = (svar: ApiSvar<{ konto: KontoUt }>): ApiSvar<InnloggetKonto> =>
  svar.ok ? { ok: true, data: { epost: svar.data.konto.epost } } : svar;

/**
 * `GET /api/konto/meg`: hvem som er innlogget. `IKKE_INNLOGGET` betyr utlogget.
 * Nettverksfeil og 5xx prøves på nytt (backend kan starte etter frontend).
 */
export async function hentMeg(signal?: AbortSignal): Promise<ApiSvar<InnloggetKonto>> {
  return tilKonto(await kall("/api/konto/meg", { signal }, erKontoSvar, {}));
}

/** `POST /api/konto/logg-inn`. Tjeneren setter økt-cookien; svaret har bare e-posten vi viser. */
export async function loggInn(
  body: InnloggingForesporsel,
  signal?: AbortSignal,
): Promise<ApiSvar<InnloggetKonto>> {
  return tilKonto(
    await kall(
      "/api/konto/logg-inn",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal,
      },
      erKontoSvar,
    ),
  );
}

/** `POST /api/konto/logg-ut` (204 uten kropp). Tjeneren sletter cookien. */
export function loggUt(signal?: AbortSignal): Promise<ApiSvar<null>> {
  return kall("/api/konto/logg-ut", { method: "POST", signal }, (kropp: unknown): kropp is null => kropp === null);
}
