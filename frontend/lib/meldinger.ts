// Alle norske meldingstekster for feilkodene i backend/app/core/feilkoder.py (AD-15).
// Backend sender aldri tekst; frontend slår opp her på kode. Nye koder legges inn
// her og i feilkoder.py i samme commit; meldinger.test.ts feiler ellers.
// Tekstene følger EXPERIENCE.md, Voice and Tone: du-form, kort, uten utropstegn.

import type { components } from "./api-typer";

export const FEILKODER = [
  "TOM_TEKST",
  "ANNONSE_FOR_LANG",
  "PDF_UGYLDIG",
  "PDF_UTEN_TEKST",
  "SPRAK_ULIKT",
  "SPRAK_IKKE_STOTTET",
  "SPRAK_FOR_KORT",
  "INGEN_NOKKELORD",
  "BARE_TESTPAR",
  "NOKKELORD_UGYLDIG",
  "GRENSE_TIME",
  "GRENSE_TRINN2",
  "TIDSAVBRUDD",
  "UGYLDIG_SVAR",
  "SITATKONTROLL_FEILET",
  "IKKE_INNLOGGET",
  "FEIL_INNLOGGING",
  "EPOST_I_BRUK",
  "SAMTYKKE_MANGLER",
  "IKKE_FUNNET",
  "UGYLDIG_FORESPORSEL",
  "INTERN_FEIL",
] as const;

export type Feilkode = (typeof FEILKODER)[number];

/** Feilkroppen fra API-et, generert fra `FeilSvar` i backend (AD-16). */
export type FeilSvar = components["schemas"]["FeilSvar"];

/** Ett element i `FeilSvar.feil`, generert fra `FeilElement` i backend. */
export type FeilElement = components["schemas"]["FeilElement"];

/**
 * Feltene frontend kjenner. Backend sender `felt` som fri tekst (`string | null`),
 * så dette er en innsnevring i frontend, ikke en egen API-type.
 */
export type Felt = "annonse" | "cv" | "pdf" | "epost" | "passord" | "navn";

/**
 * En tolket feil: den genererte `FeilElement`, men med kjent kode og felt, og med
 * `felt` og `detaljer` alltid satt (null når de mangler).
 */
export type Feil = Omit<FeilElement, "kode" | "felt" | "detaljer"> & {
  kode: Feilkode;
  felt: Felt | null;
  detaljer: NonNullable<FeilElement["detaljer"]> | null;
};

export type Melding = string | ((feil: Feil) => string);

const FELTER: readonly string[] = ["annonse", "cv", "pdf", "epost", "passord", "navn"];

const SPRAKNAVN: Record<string, string> = { nb: "norsk", en: "engelsk" };

function sprakNavn(kode: unknown): string | null {
  return typeof kode === "string" && Object.hasOwn(SPRAKNAVN, kode) ? SPRAKNAVN[kode] : null;
}

/** Teksten for SPRAK_ULIKT, med språkene fra `detaljer: {cv, annonse}`. */
export function sprakUliktTekst(sprak: { cv: unknown; annonse: unknown }): string {
  const cv = sprakNavn(sprak.cv);
  const annonse = sprakNavn(sprak.annonse);
  if (!cv || !annonse) {
    return "CV-en og annonsen er på ulike språk. Seksti-sju sammenligner bare tekster på samme språk.";
  }
  return (
    `CV-en er på ${cv}, og annonsen er på ${annonse}. ` +
    "Seksti-sju sammenligner bare tekster på samme språk. " +
    `Lim inn CV-en på ${annonse}, eller velg en ${cv} annonse.`
  );
}

/** Tekstene for feil i registreringsskjemaet (FR-17). */
export const KONTOTEKSTER = {
  epostTom: "Skriv inn e-postadressen din.",
  epostUgyldig: "Skriv en gyldig e-postadresse, for eksempel navn@eksempel.no.",
  passordForKort: "Passordet må være minst 8 tegn.",
  passordForLangt:
    "Passordet er for langt. Bruk høyst 72 byte; æ, ø og å teller som to, og enkelte tegn som fire.",
  passordUgyldig: "Passordet inneholder tegn som ikke kan brukes.",
} as const;

/** Tekstene for navnet ved «Lagre» (FR-19); grensen (120 tegn) står i backend. */
export const LAGRETEKSTER = {
  navnTomt: "Gi analysen et navn.",
  navnForLangt: "Navnet kan ha høyst 120 tegn.",
} as const;

export const MELDINGER: Record<Feilkode, Melding> = {
  TOM_TEKST: (feil) => {
    if (feil.felt === "annonse") return "Lim inn stillingsannonsen først.";
    if (feil.felt === "cv" || feil.felt === "pdf") return "Legg inn CV-en din først, som tekst eller PDF.";
    return "Fyll inn feltet først.";
  },
  ANNONSE_FOR_LANG:
    "Annonsen er for lang (over 15 000 tegn). Korte den ned til kravene og det du skal gjøre.",
  PDF_UGYLDIG: "Bare PDF-filer under 5 MB kan lastes opp.",
  PDF_UTEN_TEKST:
    "Fant ingen tekst i PDF-en. Den ser ut som et skannet bilde. Lim inn CV-en som tekst i stedet.",
  SPRAK_ULIKT: (feil) =>
    sprakUliktTekst({ cv: feil.detaljer?.cv, annonse: feil.detaljer?.annonse }),
  SPRAK_IKKE_STOTTET: (feil) =>
    `${feil.felt === "cv" ? "CV-en" : feil.felt === "annonse" ? "Annonsen" : "Teksten"} ser ut til å være på et språk vi ikke støtter. ` +
    "Seksti-sju støtter norsk og engelsk.",
  SPRAK_FOR_KORT:
    "Teksten er for kort til at vi kan se hvilket språk den er på. Skriv minst 30 ord.",
  INGEN_NOKKELORD:
    "Vi fant ingen nøkkelord i annonsen, så det vises ingen score. Sjekk at du har limt inn hele annonsen.",
  BARE_TESTPAR: "I demomodus kan du bare analysere testparene. Velg et av dem.",
  NOKKELORD_UGYLDIG: "Nøkkelordene fra forrige analyse kan ikke brukes lenger. Analyser på nytt.",
  GRENSE_TIME:
    "Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen.",
  GRENSE_TRINN2:
    "Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.",
  TIDSAVBRUDD: "Svaret tok for lang tid. Ingenting er lagret. Prøv igjen.",
  UGYLDIG_SVAR: "Vi fikk ikke et svar vi kan bruke. Prøv igjen om litt.",
  SITATKONTROLL_FEILET: "Vi klarte ikke å lage tekst som holder seg til CV-en din. Prøv igjen.",
  IKKE_INNLOGGET: "Du må logge inn for å gjøre dette.",
  FEIL_INNLOGGING: "Feil e-post eller passord.",
  EPOST_I_BRUK: "Det finnes allerede en konto med denne e-postadressen. Logg inn i stedet.",
  SAMTYKKE_MANGLER: "Kryss av for at du har lest hva vi lagrer, så kan du lage kontoen.",
  IKKE_FUNNET: "Fant ikke dette.",
  UGYLDIG_FORESPORSEL: (feil) => {
    // Feltfeil ved registrering (FR-17); `detaljer.grunn` sier hva som var galt.
    if (feil.felt === "epost") {
      return feil.detaljer?.grunn === "tom" ? KONTOTEKSTER.epostTom : KONTOTEKSTER.epostUgyldig;
    }
    if (feil.felt === "passord") {
      const grunn = feil.detaljer?.grunn;
      if (grunn === "for_kort") return KONTOTEKSTER.passordForKort;
      if (grunn === "ugyldig") return KONTOTEKSTER.passordUgyldig;
      // `for_langt`, og uten grunn: skjemaets ytre lengdegrense (1024 tegn).
      return KONTOTEKSTER.passordForLangt;
    }
    // Navnet ved «Lagre» (FR-19). Uten grunn: feltet manglet i forespørselen.
    if (feil.felt === "navn") {
      return feil.detaljer?.grunn === "for_langt" ? LAGRETEKSTER.navnForLangt : LAGRETEKSTER.navnTomt;
    }
    return "Noe ved forespørselen var ikke slik vi ventet. Prøv igjen.";
  },
  INTERN_FEIL: "Noe gikk galt hos oss. Ingenting er lagret. Prøv igjen om litt.",
};

/** Merknader i vellykkede svar (ikke feil), f.eks. `merknader: ["FA_NOKKELORD"]`. */
export const MERKNADER = {
  FA_NOKKELORD: "Annonsen har få konkrete krav. Her er de vi fant.",
} as const;

/**
 * Spørsmålet for et nøkkelord som er Ikke funnet (FR-12, EXPERIENCE.md, Voice and Tone).
 * Teksten lages her, aldri av språkmodellen, på CV-ens språk.
 */
export function sporsmalTekst(nokkelord: string, sprak: "nb" | "en"): string {
  return sprak === "en"
    ? `Do you have experience with ${nokkelord}? If so, add it yourself.`
    : `Har du erfaring med ${nokkelord}? Legg det i så fall til selv.`;
}

/** Merknaden for en setning som nevner et nøkkelord som er Ikke funnet (FR-14). */
export function markertSetningTekst(nokkelord: string): string {
  return `Denne setningen nevner «${nokkelord}», som ikke står i CV-en. Behold den bare hvis det stemmer.`;
}

const INTERN_FEIL: Feil = { kode: "INTERN_FEIL", felt: null, detaljer: null };

function erFeilkode(verdi: unknown): verdi is Feilkode {
  return typeof verdi === "string" && (FEILKODER as readonly string[]).includes(verdi);
}

function erObjekt(verdi: unknown): verdi is Record<string, unknown> {
  return typeof verdi === "object" && verdi !== null && !Array.isArray(verdi);
}

/**
 * Tolker en feilkropp fra API-et. Alt utenfor kontrakten
 * `{"feil": [{"kode", "felt", "detaljer"}]}`, også ukjente koder, blir `INTERN_FEIL`.
 */
export function tolkFeilsvar(kropp: unknown): Feil[] {
  if (!erObjekt(kropp) || !Array.isArray(kropp.feil) || kropp.feil.length === 0) {
    return [INTERN_FEIL];
  }
  const feil: Feil[] = [];
  for (const element of kropp.feil) {
    if (!erObjekt(element) || !erFeilkode(element.kode)) {
      return [INTERN_FEIL];
    }
    const felt =
      typeof element.felt === "string" && FELTER.includes(element.felt)
        ? (element.felt as Felt)
        : null;
    const detaljer = erObjekt(element.detaljer) ? element.detaljer : null;
    feil.push({ kode: element.kode, felt, detaljer });
  }
  return feil;
}

/** Norsk tekst for én feil. Ukjente koder gir teksten for `INTERN_FEIL`. */
export function meldingFor(feil: Feil | { kode: unknown; felt?: unknown; detaljer?: unknown }): string {
  const [tolket] = tolkFeilsvar({ feil: [feil] });
  const melding = MELDINGER[tolket.kode];
  return typeof melding === "function" ? melding(tolket) : melding;
}
