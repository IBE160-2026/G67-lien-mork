// Visningen av endringen etter en ny analyse (FR-10; EXPERIENCE.md, Suksess: ny score).
// Bare formatering av det API-et har gitt i `endring`: tallene er `forrige_score` og
// `ny_score`, forskjellen er en ren subtraksjon av to gitte heltall for visning, og
// endrede nøkkelord kommer fra `endring.endrede`. Ingen klassifisering eller sammenligning
// av nøkkelord skjer her.
import type { AnalyseResultat } from "./api";
import { STATUSVISNING } from "./statusvisning";

export type Endring = NonNullable<AnalyseResultat["endring"]>;

export interface ScoreDelta {
  forrige: number;
  ny: number;
  retning: "opp" | "ned" | "lik";
  /** «↑ 7 poeng», «↓ 3 poeng» eller «Ingen endring i score». */
  endringTekst: string;
  /** Hele setningen: «Forrige analyse 58 → Ny analyse 65, ↑ 7 poeng». */
  tekst: string;
}

/** Deltaet mellom to gitte scorer. */
export function scoreDelta(forrige: number, ny: number): ScoreDelta {
  const forskjell = ny - forrige;
  const retning = forskjell > 0 ? "opp" : forskjell < 0 ? "ned" : "lik";
  const endringTekst =
    retning === "opp"
      ? `↑ ${forskjell} poeng`
      : retning === "ned"
        ? `↓ ${-forskjell} poeng`
        : "Ingen endring i score";
  return {
    forrige,
    ny,
    retning,
    endringTekst,
    tekst: `Forrige analyse ${forrige} → Ny analyse ${ny}, ${endringTekst}`,
  };
}

export interface EndretLinje {
  indeks: number;
  nokkelord: string;
  fra: string;
  til: string;
  /** «budsjettering: Ikke funnet → Treff». */
  tekst: string;
}

/**
 * Endrede nøkkelord i rekkefølgen fra `endring.endrede`, med teksten slått opp på
 * `indeks` i resultatet. En indeks som ikke finnes i resultatet, eller en ukjent status,
 * hoppes over.
 */
export function endredeLinjer(endring: Endring, nokkelord: AnalyseResultat["nokkelord"]): EndretLinje[] {
  const linjer: EndretLinje[] = [];
  for (const endret of endring.endrede) {
    const ord = nokkelord.find((n) => n.indeks === endret.indeks);
    if (!ord || !Object.hasOwn(STATUSVISNING, endret.fra) || !Object.hasOwn(STATUSVISNING, endret.til)) continue;
    const fra = STATUSVISNING[endret.fra].navn;
    const til = STATUSVISNING[endret.til].navn;
    linjer.push({ indeks: endret.indeks, nokkelord: ord.tekst, fra, til, tekst: `${ord.tekst}: ${fra} → ${til}` });
  }
  return linjer;
}

/** Nøkkelordtekstene fra et resultat i `indeks`-rekkefølge, slik de sendes tilbake ved ny analyse. */
export function nokkelordTekster(resultat: Pick<AnalyseResultat, "nokkelord">): string[] {
  return [...resultat.nokkelord].sort((a, b) => a.indeks - b.indeks).map((n) => n.tekst);
}
