import { FeilKort } from "@/components/FeilKort";
import { TilstandsKort } from "@/components/TilstandsKort";
import type { TilbakevendendeGapUt } from "@/lib/api";
import { meldingFor, type Feil } from "@/lib/meldinger";

export const FOR_FA_ANALYSER = "Gap som går igjen vises her når du har lagret to analyser.";
export const INGEN_GAP_IGJEN = "Ingen gap går igjen ennå.";

export type GapTilstand =
  | { tilstand: "laster" }
  | { tilstand: "feil"; feil: Feil }
  | { tilstand: "klar"; gap: TilbakevendendeGapUt[] };

/**
 * «Gap som går igjen» i Historikk (FR-21; EXPERIENCE.md, Tilbakevendende gap): nøkkelord som
 * er Ikke funnet i minst to lagrede analyser, som «SQL: Ikke funnet i 3 av 5 analyser».
 * Rekkefølgen, tallene og teksten (formen fra den nyeste analysen) kommer fra `GET /api/gap`;
 * her regnes ingenting. Med færre enn to lagrede analyser vises bare forklaringen. Engelske
 * nøkkelord får `lang="en"`.
 */
export function GapSomGarIgjen({
  antallAnalyser,
  gap,
  vedProvIgjen,
}: {
  /** Antall lagrede analyser i historikken. */
  antallAnalyser: number;
  gap: GapTilstand;
  vedProvIgjen: () => void;
}) {
  return (
    <section aria-labelledby="gap-igjen-tittel" className="mt-7">
      <h2 id="gap-igjen-tittel" className="m-0 text-group-title text-ink">
        Gap som går igjen
      </h2>
      <div className="mt-3" aria-live="polite" aria-busy={antallAnalyser >= 2 && gap.tilstand === "laster"}>
        {antallAnalyser < 2 ? (
          <TilstandsKort>
            <p className="m-0 font-semibold">{FOR_FA_ANALYSER}</p>
          </TilstandsKort>
        ) : gap.tilstand === "laster" ? (
          <p className="m-0 text-ink-muted">Henter gapene…</p>
        ) : gap.tilstand === "feil" ? (
          <FeilKort melding={meldingFor(gap.feil)} vedHandling={vedProvIgjen} varsle={false} />
        ) : gap.gap.length === 0 ? (
          <TilstandsKort>
            <p className="m-0 font-semibold">{INGEN_GAP_IGJEN}</p>
          </TilstandsKort>
        ) : (
          <ul
            aria-labelledby="gap-igjen-tittel"
            className="m-0 flex list-none flex-col gap-3 rounded-xl border-2 border-gap bg-surface p-4 @bred:rounded-card @bred:p-5"
          >
            {gap.gap.map((g) => (
              <li
                key={`${g.sprak}:${g.tekst}`}
                className="rounded-md bg-canvas p-4 text-ink [overflow-wrap:anywhere]"
              >
                <span lang={g.sprak === "en" ? "en" : undefined} className="text-item-title">
                  {g.tekst}
                </span>
                : Ikke funnet i {g.antall} av {g.av} analyser
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
