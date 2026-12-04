import type { AnalyseOversiktUt } from "@/lib/api";
import { meldingFor, type Feil } from "@/lib/meldinger";

/** Datoen i studentens lokale tid, f.eks. «3. desember 2026». */
export function lokalDato(iso: string): string {
  const dato = new Date(iso);
  if (Number.isNaN(dato.getTime())) return iso;
  return dato.toLocaleDateString("nb-NO", { day: "numeric", month: "long", year: "numeric" });
}

export type RadHandling = "apne" | "gjenbruk";

/**
 * Én lagret analyse i Historikk (EXPERIENCE.md, Historikkrad): dato, navnet studenten ga og
 * scoren, og handlingene «Åpne» og «Analyser lagret CV mot ny annonse». Navnet får
 * `lang="en"` når analysen er på engelsk. Knappene beskrives av navnet, så skjermlesere hører
 * hvilken analyse de gjelder. Mens en handling går, er begge avslått (`aria-disabled`).
 */
export function HistorikkRad({
  analyse,
  pagar,
  feil,
  vedHandling,
}: {
  analyse: AnalyseOversiktUt;
  /** Handlingen som går for denne raden, eller null. */
  pagar: RadHandling | null;
  /** Feilen fra siste handling på raden, eller null. */
  feil: Feil | null;
  vedHandling: (handling: RadHandling) => void;
}) {
  const navnId = `analyse-${analyse.id}-navn`;
  const feilId = `analyse-${analyse.id}-feil`;
  const lang = analyse.sprak === "en" ? "en" : undefined;
  const opptatt = pagar !== null;
  const beskrivelse = feil ? `${navnId} ${feilId}` : navnId;

  return (
    <li className="rounded-xl border-2 border-line bg-surface p-4 @bred:rounded-card @bred:p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="m-0 text-note text-ink-muted">
            <time dateTime={analyse.opprettet}>{lokalDato(analyse.opprettet)}</time>
          </p>
          <h3 id={navnId} lang={lang} className="m-0 mt-1 text-item-title text-ink [overflow-wrap:anywhere]">
            {analyse.navn}
          </h3>
        </div>
        <p className="m-0 flex shrink-0 flex-col items-end text-ink">
          <span className="sr-only">Score {analyse.score} av 100</span>
          <span aria-hidden="true" className="text-stat-number-mobil">
            {analyse.score}
          </span>
          <span aria-hidden="true" className="text-note text-ink-muted">
            av 100
          </span>
        </p>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
        <button
          type="button"
          onClick={() => !opptatt && vedHandling("apne")}
          aria-disabled={opptatt || undefined}
          aria-describedby={beskrivelse}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent aria-disabled:cursor-default"
        >
          {pagar === "apne" ? "Åpner…" : "Åpne"}
        </button>
        <button
          type="button"
          onClick={() => !opptatt && vedHandling("gjenbruk")}
          aria-disabled={opptatt || undefined}
          aria-describedby={beskrivelse}
          className="inline-flex min-h-tap cursor-pointer items-center border-0 bg-transparent p-0 text-left font-extrabold text-accent hover:underline focus-visible:underline aria-disabled:cursor-default"
        >
          {pagar === "gjenbruk" ? "Henter CV-en…" : "Analyser lagret CV mot ny annonse"}
        </button>
      </div>
      {feil && (
        <p id={feilId} role="alert" className="m-0 mt-2 flex gap-2 text-ink">
          <span aria-hidden="true" className="font-black text-gap">
            ✕
          </span>
          <span>{meldingFor(feil)}</span>
        </p>
      )}
    </li>
  );
}
