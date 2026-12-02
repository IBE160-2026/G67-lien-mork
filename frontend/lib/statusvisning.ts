// Visningen av de tre statusene (DESIGN.md, status-badge-*, stat-tile-*, classification-card).
// Status vises aldri bare med farge: hver status har ikon og tekst. Rekkefølgen er alltid
// Treff, Delvis treff, Ikke funnet.
import type { Klassifisering } from "./api";

export interface Statusvisning {
  ikon: string;
  navn: string;
  /** Tekst i statusfargen på `-bg`-flaten (fliser, merker, ikon i gruppetittel). */
  flate: string;
  /** Kant i statusfargen (gruppekort). */
  kant: string;
}

export const STATUSER: readonly Klassifisering[] = ["treff", "delvis_treff", "ikke_funnet"];

export const STATUSVISNING: Record<Klassifisering, Statusvisning> = {
  treff: { ikon: "✓", navn: "Treff", flate: "bg-hit-bg text-hit", kant: "border-hit" },
  delvis_treff: {
    ikon: "◐",
    navn: "Delvis treff",
    flate: "bg-partial-bg text-partial",
    kant: "border-partial",
  },
  ikke_funnet: { ikon: "✕", navn: "Ikke funnet", flate: "bg-gap-bg text-gap", kant: "border-gap" },
};
