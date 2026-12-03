// Ren tekst for «Kopier»-knappene (FR-16; EXPERIENCE.md, Interaction Primitives: Kopiering).
// Teksten bygges bare av segmentene og strengene API-et har gitt: ingen søk i tekst,
// ingen markering og ingen sitathenvisninger (AD-4).
import type {
  AnalyseResultat,
  BrevdisposisjonUt,
  BrevutkastUt,
  ForslagUt,
  NokkelordResultat,
  OmskrivingUt,
  Setning,
  Sitat,
} from "./api";

/**
 * Om sitatet har noe å vise: minst én del med tegn som ikke er mellomrom. Et tomt
 * sitat behandles overalt som om det mangler (ingen tomme «»).
 */
export function harInnhold(sitat: Sitat | null | undefined): sitat is Sitat {
  return !!sitat && sitat.deler.some((del) => del.tekst.trim() !== "");
}

/** Sitatet som ren tekst: delene satt sammen uten utheving, mellomrom og linjeskift slått sammen. */
export function sitatTekst(sitat: Sitat): string {
  return sitat.deler
    .map((del) => del.tekst)
    .join("")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Nøkkelordene i gapanalysen, i `gap`-rekkefølgen fra API-et. Indekser som ikke finnes
 * i `nokkelord`, hoppes over.
 */
export function gapNokkelord(resultat: Pick<AnalyseResultat, "gap" | "nokkelord">): NokkelordResultat[] {
  const etterIndeks = new Map(resultat.nokkelord.map((ord) => [ord.indeks, ord]));
  return resultat.gap.flatMap((indeks) => {
    const ord = etterIndeks.get(indeks);
    return ord ? [ord] : [];
  });
}

/**
 * Gapanalysen som ren tekst, én nummerert linje per nøkkelord:
 * «1. budsjettering – Annonsen: «Hjelpe til med budsjettering …»». Uten annonseutdrag
 * (eller med et tomt) står bare nøkkelordet.
 */
export function gapanalyseTekst(resultat: Pick<AnalyseResultat, "gap" | "nokkelord">): string {
  return gapNokkelord(resultat)
    .map((ord, i) => {
      const linje = `${i + 1}. ${ord.tekst}`;
      return harInnhold(ord.annonse_sitat)
        ? `${linje} – Annonsen: «${sitatTekst(ord.annonse_sitat)}»`
        : linje;
    })
    .join("\n");
}

// --- Trinn 2 (story 3.4) ------------------------------------------------------------------

/** Setningene satt sammen med ett mellomrom, uten markering eller forklaring. */
export function setningerTekst(setninger: readonly Setning[]): string {
  return setninger
    .map((setning) => setning.tekst.trim())
    .filter((tekst) => tekst !== "")
    .join(" ");
}

/** Et forbedringsforslag: bare rådet, uten nøkkelord og uten sitathenvisning. */
export function forslagTekst(forslag: Pick<ForslagUt, "rad">): string {
  return forslag.rad.trim();
}

/** En omskrevet tekst: bare den omskrevne teksten, ikke sitatet den erstatter. */
export function omskrivingTekst(omskriving: Pick<OmskrivingUt, "omskrevet">): string {
  return omskriving.omskrevet.trim();
}

export const DISPOSISJON_DELER = {
  innledning: "Innledning",
  motivasjon: "Motivasjon",
  relevant_erfaring: "Relevant erfaring",
  avslutning: "Avslutning",
} as const;

/**
 * Brevdisposisjonen som én ren tekst: hver del med overskrift, erfaringspunktene som
 * kulepunkter («- …»), delene skilt med en tom linje. Ingen «Bygger på» og ingen
 * markering. Deler uten tekst hoppes over.
 */
export function brevdisposisjonTekst(disposisjon: BrevdisposisjonUt): string {
  const punkter = disposisjon.relevant_erfaring
    .map((punkt) => setningerTekst(punkt.setninger))
    .filter((tekst) => tekst !== "")
    .map((tekst) => `- ${tekst}`)
    .join("\n");
  const deler: [string, string][] = [
    [DISPOSISJON_DELER.innledning, setningerTekst(disposisjon.innledning)],
    [DISPOSISJON_DELER.motivasjon, setningerTekst(disposisjon.motivasjon)],
    [DISPOSISJON_DELER.relevant_erfaring, punkter],
    [DISPOSISJON_DELER.avslutning, setningerTekst(disposisjon.avslutning)],
  ];
  return deler
    .filter(([, tekst]) => tekst !== "")
    .map(([overskrift, tekst]) => `${overskrift}\n${tekst}`)
    .join("\n\n");
}

/**
 * Søknadsbrevutkastet som én ren tekst: avsnittene skilt med en tom linje. Ingen
 * «Bygger på», ingen ⚠ og ingen forklaring for markerte setninger; selve setningen
 * kopieres som den står.
 */
export function brevutkastTekst(utkast: BrevutkastUt): string {
  return utkast.avsnitt
    .map((avsnitt) => setningerTekst(avsnitt.setninger))
    .filter((tekst) => tekst !== "")
    .join("\n\n");
}
