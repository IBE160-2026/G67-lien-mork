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
export type ForbedreForesporsel = components["schemas"]["ForbedreForesporsel"];
export type ForbedreSvar = components["schemas"]["ForbedreSvar"];
export type Skrivemodus = ForbedreSvar["skrivemodus"];
export type ForslagUt = components["schemas"]["ForslagUt"];
export type Sporsmal = components["schemas"]["Sporsmal"];
export type Setning = components["schemas"]["Setning"];
export type BrevdisposisjonUt = components["schemas"]["BrevdisposisjonUt"];
export type OmskrivingUt = components["schemas"]["OmskrivingUt"];
export type BrevutkastUt = components["schemas"]["BrevutkastUt"];

/** Svaret fra et API-kall: enten data eller tolkede feil (aldri begge). */
export type ApiSvar<T> = { ok: true; data: T } | { ok: false; feil: Feil[] };

function erObjekt(verdi: unknown): verdi is Record<string, unknown> {
  return typeof verdi === "object" && verdi !== null && !Array.isArray(verdi);
}

const erSprak = (verdi: unknown): verdi is "nb" | "en" => verdi === "nb" || verdi === "en";

const intern = (): ApiSvar<never> => ({ ok: false, feil: tolkFeilsvar(null) });

async function lesJson(svar: Response): Promise<unknown> {
  try {
    return await svar.json();
  } catch {
    return null;
  }
}

/**
 * Ett kall mot API-et med relativ sti. Gyldig svar gir `data`; feil etter feilkontrakten
 * gir de tolkede feilene; alt annet (også nettverksfeil) gir `INTERN_FEIL`.
 */
export async function kall<T>(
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
    erSprak(kropp.sprak) &&
    typeof kropp.nokkelord_token === "string" &&
    Array.isArray(kropp.nokkelord) &&
    erObjekt(kropp.fordeling) &&
    Array.isArray(kropp.gap) &&
    Array.isArray(kropp.merknader) &&
    typeof kropp.nokkelord_gjenbrukt === "boolean" &&
    typeof kropp.trinn2_tilgjengelig === "boolean"
  );
}

function erForbedreSvar(kropp: unknown): kropp is ForbedreSvar {
  return (
    erObjekt(kropp) &&
    (kropp.skrivemodus === "foresla" || kropp.skrivemodus === "skriv_om") &&
    erSprak(kropp.sprak) &&
    Array.isArray(kropp.forslag) &&
    Array.isArray(kropp.sporsmal) &&
    Array.isArray(kropp.omskrivinger) &&
    (kropp.brevdisposisjon === null || erObjekt(kropp.brevdisposisjon)) &&
    (kropp.brevutkast === null || erObjekt(kropp.brevutkast)) &&
    // Foreslå har alltid en brevdisposisjon (AD-11).
    (kropp.skrivemodus !== "foresla" || erObjekt(kropp.brevdisposisjon))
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
        erSprak(par.sprak) &&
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
 * `POST /api/forbedre` (AD-20): én generering i trinn 2. Klienten sender bare tekstene,
 * nøkkelordene med tokenet og skrivemodusen; aldri klassifisering, score eller sitater.
 * Ingen nye forsøk her: servicen har sitt eget budsjett.
 */
export function postForbedre(
  body: ForbedreForesporsel,
  signal?: AbortSignal,
): Promise<ApiSvar<ForbedreSvar>> {
  return kall(
    "/api/forbedre",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    },
    erForbedreSvar,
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

export type CvSvar = components["schemas"]["CvSvar"];

/** Største PDF som kan lastes opp (5 MB); tjeneren håndhever samme grense (AD-22). */
export const MAKS_PDF = 5 * 1024 * 1024;

/** Filtyper nettlesere og systemer bruker for PDF. */
const PDF_TYPER: readonly string[] = ["application/pdf", "application/x-pdf", "application/acrobat"];

const PDF_UGYLDIG: Feil = { kode: "PDF_UGYLDIG", felt: "pdf", detaljer: null };

/**
 * Forhåndssjekk før opplasting: filer over 5 MB og filer som ikke er PDF avvises med
 * samme kode som tjeneren ville gitt. Uten filtype (enkelte systemer) avgjør filnavnet;
 * tjeneren sjekker uansett at filen starter med `%PDF-`.
 */
export function sjekkPdf(fil: File): Feil | null {
  const erPdf =
    PDF_TYPER.includes(fil.type) || (fil.type === "" && fil.name.toLowerCase().endsWith(".pdf"));
  return erPdf && fil.size <= MAKS_PDF ? null : PDF_UGYLDIG;
}

function erCvSvar(kropp: unknown): kropp is CvSvar {
  return erObjekt(kropp) && typeof kropp.cv === "string";
}

/**
 * `POST /api/cv/pdf` (AD-22): sender PDF-en som `multipart/form-data` i feltet `fil` og
 * får tilbake den utleste, kanoniske teksten. Forhåndssjekken stopper åpenbart feil
 * filer uten kall.
 */
export function postPdf(fil: File, signal?: AbortSignal): Promise<ApiSvar<CvSvar>> {
  const feil = sjekkPdf(fil);
  if (feil) return Promise.resolve({ ok: false, feil: [feil] });
  const skjema = new FormData();
  skjema.append("fil", fil);
  // Ingen Content-Type her: nettleseren setter den med multipart-grensen.
  return kall("/api/cv/pdf", { method: "POST", body: skjema, signal }, erCvSvar);
}

export type KontoForesporsel = components["schemas"]["KontoForesporsel"];
export type KontoSvar = components["schemas"]["KontoSvar"];

export function erKontoSvar(kropp: unknown): kropp is KontoSvar {
  return (
    erObjekt(kropp) &&
    erObjekt(kropp.konto) &&
    typeof kropp.konto.id === "string" &&
    typeof kropp.konto.epost === "string"
  );
}

/**
 * `POST /api/konto` (FR-17, AD-13): oppretter en konto med samtykke. Svaret har bare
 * kontoens id og e-post; innlogging er et eget kall. Passordet logges eller lagres aldri her.
 */
export function postKonto(body: KontoForesporsel, signal?: AbortSignal): Promise<ApiSvar<KontoSvar>> {
  return kall(
    "/api/konto",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    },
    erKontoSvar,
  );
}

export type LagreAnalyseForesporsel = components["schemas"]["LagreAnalyseForesporsel"];
export type LagretAnalyseSvar = components["schemas"]["LagretAnalyseSvar"];

function erLagretAnalyseSvar(kropp: unknown): kropp is LagretAnalyseSvar {
  return (
    erObjekt(kropp) &&
    typeof kropp.id === "string" &&
    typeof kropp.navn === "string" &&
    typeof kropp.lagret_cv_id === "string"
  );
}

/**
 * Forespørselen for «Lagre» (FR-19, AD-19), bygd bare av økten: navnet, tekstene,
 * nøkkelordene med tokenet, eventuelt trinn 2-svaret og id-en til CV-en fra forrige lagring
 * i økten (så samme CV ikke lagres to ganger). Aldri score eller klassifisering; tjeneren
 * regner analysen på nytt.
 */
export function lagreForesporsel(
  navn: string,
  resultat: AnalyseResultat,
  trinn2: ForbedreSvar | null,
  lagretCvId: string | null = null,
): LagreAnalyseForesporsel {
  return {
    navn,
    cv: resultat.cv,
    annonse: resultat.annonse,
    nokkelord: resultat.nokkelord.map((ord) => ord.tekst),
    nokkelord_token: resultat.nokkelord_token,
    ...(trinn2 ? { trinn2 } : {}),
    ...(lagretCvId ? { lagret_cv_id: lagretCvId } : {}),
  };
}

function sendLagring(
  sti: string,
  metode: "POST" | "PUT",
  body: LagreAnalyseForesporsel,
  signal?: AbortSignal,
): Promise<ApiSvar<LagretAnalyseSvar>> {
  return kall(
    sti,
    {
      method: metode,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    },
    erLagretAnalyseSvar,
  );
}

/** `POST /api/analyser`: lagrer analysen som en ny rad. Krever innlogging (cookien). */
export function lagreAnalyse(
  body: LagreAnalyseForesporsel,
  signal?: AbortSignal,
): Promise<ApiSvar<LagretAnalyseSvar>> {
  return sendLagring("/api/analyser", "POST", body, signal);
}

/** `PUT /api/analyser/{id}`: lagrer analysen i økten på nytt over samme rad (AD-19). */
export function oppdaterAnalyse(
  id: string,
  body: LagreAnalyseForesporsel,
  signal?: AbortSignal,
): Promise<ApiSvar<LagretAnalyseSvar>> {
  return sendLagring(`/api/analyser/${encodeURIComponent(id)}`, "PUT", body, signal);
}

export type AnalyseOversiktUt = components["schemas"]["AnalyseOversiktUt"];
export type LagretAnalyseUt = components["schemas"]["LagretAnalyseUt"];
export type LagretCvUt = components["schemas"]["LagretCvUt"];
export type LagretCvOversiktUt = components["schemas"]["LagretCvOversiktUt"];

function erAnalyseOversikt(rad: unknown): rad is AnalyseOversiktUt {
  return (
    erObjekt(rad) &&
    typeof rad.id === "string" &&
    typeof rad.navn === "string" &&
    typeof rad.score === "number" &&
    erSprak(rad.sprak) &&
    typeof rad.opprettet === "string" &&
    typeof rad.lagret_cv_id === "string"
  );
}

function erAnalyseOversiktListe(kropp: unknown): kropp is AnalyseOversiktUt[] {
  return Array.isArray(kropp) && kropp.every(erAnalyseOversikt);
}

function erLagretAnalyse(kropp: unknown): kropp is LagretAnalyseUt {
  return (
    erObjekt(kropp) &&
    typeof kropp.id === "string" &&
    typeof kropp.navn === "string" &&
    erSprak(kropp.sprak) &&
    typeof kropp.opprettet === "string" &&
    typeof kropp.lagret_cv_id === "string" &&
    erAnalyseResultat(kropp.resultat) &&
    (kropp.trinn2 === null || erForbedreSvar(kropp.trinn2))
  );
}

function erLagretCv(kropp: unknown): kropp is LagretCvUt {
  return (
    erObjekt(kropp) &&
    typeof kropp.id === "string" &&
    erSprak(kropp.sprak) &&
    typeof kropp.opprettet === "string" &&
    typeof kropp.cv === "string"
  );
}

/**
 * `GET /api/analyser` (FR-20): kontoens lagrede analyser, nyeste først. `IKKE_INNLOGGET`
 * betyr at økten er utløpt.
 */
export function hentAnalyser(signal?: AbortSignal): Promise<ApiSvar<AnalyseOversiktUt[]>> {
  return kall("/api/analyser", { signal }, erAnalyseOversiktListe);
}

/** `GET /api/analyser/{id}`: øyeblikksbildet slik det ble lagret (AD-19). */
export function hentLagretAnalyse(id: string, signal?: AbortSignal): Promise<ApiSvar<LagretAnalyseUt>> {
  return kall(`/api/analyser/${encodeURIComponent(id)}`, { signal }, erLagretAnalyse);
}

/**
 * `GET /api/cver/{id}`: den lagrede CV-en med tekst. Teksten postes som vanlig tekst i
 * trinn 1 og 2; `lagret_cv_id` sendes aldri dit (AD-19).
 */
export function hentLagretCv(id: string, signal?: AbortSignal): Promise<ApiSvar<LagretCvUt>> {
  return kall(`/api/cver/${encodeURIComponent(id)}`, { signal }, erLagretCv);
}

export type GapSvar = components["schemas"]["GapSvar"];
export type TilbakevendendeGapUt = components["schemas"]["TilbakevendendeGapUt"];

function erTilbakevendendeGap(rad: unknown): rad is TilbakevendendeGapUt {
  return (
    erObjekt(rad) &&
    typeof rad.tekst === "string" &&
    erSprak(rad.sprak) &&
    Number.isInteger(rad.antall) &&
    Number.isInteger(rad.av)
  );
}

function erGapSvar(kropp: unknown): kropp is GapSvar {
  return erObjekt(kropp) && Array.isArray(kropp.gap) && kropp.gap.every(erTilbakevendendeGap);
}

/**
 * `GET /api/gap` (FR-21): nøkkelord som er Ikke funnet i minst to av kontoens lagrede
 * analyser, størst først. Tjeneren regner ut og sorterer; frontend viser bare.
 */
export function hentGap(signal?: AbortSignal): Promise<ApiSvar<GapSvar>> {
  return kall("/api/gap", { signal }, erGapSvar);
}

export type MineDataUt = components["schemas"]["MineDataUt"];
export type MineDataCvUt = components["schemas"]["MineDataCvUt"];
export type MineDataKontoUt = components["schemas"]["MineDataKontoUt"];

function erMineDataCv(rad: unknown): rad is MineDataCvUt {
  return (
    erObjekt(rad) &&
    typeof rad.id === "string" &&
    erSprak(rad.sprak) &&
    typeof rad.opprettet === "string" &&
    typeof rad.utdrag === "string"
  );
}

function erMineData(kropp: unknown): kropp is MineDataUt {
  return (
    erObjekt(kropp) &&
    erObjekt(kropp.konto) &&
    typeof kropp.konto.epost === "string" &&
    typeof kropp.konto.samtykke_tid === "string" &&
    typeof kropp.konto.opprettet === "string" &&
    Array.isArray(kropp.cver) &&
    kropp.cver.every(erMineDataCv) &&
    erAnalyseOversiktListe(kropp.analyser)
  );
}

/**
 * `GET /api/mine-data` (FR-22): kontoen, alle lagrede CV-er (med de første 80 tegnene) og
 * alle lagrede analyser, nyeste først. `IKKE_INNLOGGET` betyr at økten er utløpt.
 */
export function hentMineData(signal?: AbortSignal): Promise<ApiSvar<MineDataUt>> {
  return kall("/api/mine-data", { signal }, erMineData);
}

/** Et svar på 204 har ingen kropp; `lesJson` gir da `null`. */
const ingenKropp = (kropp: unknown): kropp is null => kropp === null;

function slett(sti: string, signal?: AbortSignal): Promise<ApiSvar<null>> {
  return kall(sti, { method: "DELETE", signal }, ingenKropp);
}

/** `DELETE /api/analyser/{id}` (FR-23): sletter analysen for godt (204 uten kropp). */
export function slettAnalyse(id: string, signal?: AbortSignal): Promise<ApiSvar<null>> {
  return slett(`/api/analyser/${encodeURIComponent(id)}`, signal);
}

/** `DELETE /api/cver/{id}` (FR-23): sletter den lagrede CV-en og analysene som bruker den. */
export function slettCv(id: string, signal?: AbortSignal): Promise<ApiSvar<null>> {
  return slett(`/api/cver/${encodeURIComponent(id)}`, signal);
}

/**
 * `DELETE /api/konto` (FR-23): sletter kontoen og alt som er lagret. Tjeneren sletter
 * cookien som ved utlogging; et gammelt token gir deretter `IKKE_INNLOGGET`.
 */
export function slettKonto(signal?: AbortSignal): Promise<ApiSvar<null>> {
  return slett("/api/konto", signal);
}
