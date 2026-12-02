// Ren tekst for «Kopier»-knappene (FR-16; EXPERIENCE.md, Interaction Primitives: Kopiering).
// Teksten bygges bare av segmentene og strengene API-et har gitt: ingen søk i tekst,
// ingen markering og ingen sitathenvisninger (AD-4).
import type { AnalyseResultat, NokkelordResultat, Sitat } from "./api";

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
