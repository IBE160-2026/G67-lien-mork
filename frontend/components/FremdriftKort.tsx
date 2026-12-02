"use client";

import { useEffect, useState, type ReactNode } from "react";
import { KiPille } from "./KiPille";
import { KodePille } from "./KodePille";

const TRINN: { tekst: string; pille: ReactNode }[] = [
  { tekst: "Leser CV-en", pille: null },
  { tekst: "Henter nøkkelord fra annonsen", pille: <KiPille /> },
  { tekst: "Regner ut score", pille: <KodePille /> },
];

/**
 * Når hvert trinn starter, i millisekunder etter at analysen startet. Fremdriften er
 * bare en tidsstyrt visning i frontend (ingen statusrute); svaret kan komme når som helst.
 */
const START_DEMO = [0, 500, 1000];
const START_NORMAL = [0, 1000, 9000];

export const VENTETID_TEKST = "Det kan ta opptil 15 sekunder.";

/**
 * Fremdriftskortet (DESIGN.md, state-card; EXPERIENCE.md, Lasting med fremdrift):
 * tre trinn med KI- og Kode-merke. Ventetiden vises bare i normal modus.
 */
export function FremdriftKort({ demomodus, id }: { demomodus: boolean; id?: string }) {
  const [aktivt, setAktivt] = useState(0);

  useEffect(() => {
    const starter = demomodus ? START_DEMO : START_NORMAL;
    const tidtakere = starter.slice(1).map((ms, i) => setTimeout(() => setAktivt(i + 1), ms));
    return () => tidtakere.forEach(clearTimeout);
  }, [demomodus]);

  return (
    <div
      id={id}
      className="rounded-xl border-2 border-line-strong bg-surface px-5 py-4 text-ink"
    >
      <p className="m-0 font-black">Analyserer…</p>
      <ol className="m-0 mt-2 flex list-none flex-col gap-2 p-0">
        {TRINN.map(({ tekst, pille }, i) => {
          const tilstand = i < aktivt ? "ferdig" : i === aktivt ? "aktivt" : "venter";
          return (
            <li
              key={tekst}
              aria-current={tilstand === "aktivt" ? "step" : undefined}
              className="flex flex-wrap items-center gap-x-3 gap-y-1"
            >
              <span
                aria-hidden="true"
                className={
                  "inline-grid size-6 shrink-0 place-items-center rounded-full border-2 text-status-label " +
                  (tilstand === "ferdig"
                    ? "border-accent bg-accent text-on-accent"
                    : tilstand === "aktivt"
                      ? "border-accent border-dashed text-accent"
                      : "border-line-strong text-ink-muted")
                }
              >
                {tilstand === "ferdig" ? "✓" : i + 1}
              </span>
              <span
                className={
                  tilstand === "venter" ? "font-semibold text-ink-muted" : tilstand === "aktivt" ? "font-black" : "font-semibold"
                }
              >
                {tekst}
                <span className="sr-only">
                  {tilstand === "ferdig" ? " (ferdig)" : tilstand === "aktivt" ? " (pågår)" : " (venter)"}
                </span>
              </span>
              {pille}
            </li>
          );
        })}
      </ol>
      {!demomodus && <p className="m-0 mt-3 text-note text-ink-muted">{VENTETID_TEKST}</p>}
      {/* Bare gjeldende trinn meldes, ikke hele kortet ved hvert trinn. */}
      <p aria-live="polite" className="sr-only">
        {TRINN[aktivt].tekst}
      </p>
    </div>
  );
}
