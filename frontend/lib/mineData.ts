// Tekstene på Mine data (FR-22, FR-23; EXPERIENCE.md, Voice and Tone og State Patterns).

export const TOM_CVER = "Ingen lagrede CV-er ennå. Gjør en analyse og trykk «Lagre»";
export const TOM_ANALYSER = "Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»";

/** Bekreftelsen før en analyse slettes. */
export function bekreftAnalyseTekst(navn: string): string {
  return `Slette analysen «${navn}»? Det kan ikke angres.`;
}

/** Bekreftelsen før en lagret CV (og analysene som bruker den) slettes. */
export const BEKREFT_CV = "Slette CV-en og analysene som bruker den? Det kan ikke angres.";

/** Bekreftelsen før kontoen slettes; knappen heter «Slett alt». */
export const BEKREFT_KONTO =
  "Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.";

/** «1 CV», «2 CV-er», «1 analyse», «3 analyser». */
export function antallTekst(antall: number, entall: string, flertall: string): string {
  return `${antall} ${antall === 1 ? entall : flertall}`;
}
