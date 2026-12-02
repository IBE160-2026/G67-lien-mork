// Segmentene i scoreringen (DESIGN.md, ring-score). Bare tegning, ingen score-regel:
// ringen er fylt til `score` fra API-et (holdt innenfor 0–100). Treff-segmentet er
// antallet Treff av alle nøkkelordene (fra `fordeling`), og Delvis treff er resten av
// den fylte delen etter Treff. Uten Delvis treff er Treff hele den fylte delen, så
// avrunding ikke gir en umalt flik. Med Delvis treff blir det segmentet aldri borte:
// det får minst MIN_DELVIS av omkretsen, og Treff kortes inn om nødvendig.
import type { Fordeling } from "./api";

/** Minste synlige lengde for Delvis treff, som andel av omkretsen. */
export const MIN_DELVIS = 0.02;

/** Lengdene som andeler (0–1) av omkretsen. Treff tegnes først, så Delvis treff. */
export interface RingSegmenter {
  treff: number;
  delvis: number;
}

function klem(verdi: number): number {
  return Math.min(Math.max(verdi, 0), 1);
}

export function ringSegmenter(score: number, fordeling: Fordeling): RingSegmenter {
  const fylt = klem(score / 100);
  const antall = fordeling.treff + fordeling.delvis_treff + fordeling.ikke_funnet;
  if (antall <= 0) return { treff: 0, delvis: 0 };

  if (fordeling.delvis_treff <= 0) {
    return { treff: fordeling.treff > 0 ? fylt : 0, delvis: 0 };
  }

  const treffAndel = fordeling.treff > 0 ? Math.min(klem(fordeling.treff / antall), fylt) : 0;
  const delvis = Math.min(Math.max(fylt - treffAndel, MIN_DELVIS), 1);
  const treff = Math.max(0, Math.min(treffAndel, fylt - delvis));
  return { treff, delvis };
}
