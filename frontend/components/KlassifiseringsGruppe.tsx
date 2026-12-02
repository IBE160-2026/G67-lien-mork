import type { Klassifisering, NokkelordResultat } from "@/lib/api";
import { STATUSVISNING } from "@/lib/statusvisning";
import { NokkelordKort } from "./NokkelordKort";

/**
 * Sammenleggbart gruppekort per status (DESIGN.md, classification-card; EXPERIENCE.md,
 * Sammenleggbare grupper): `details/summary`, åpent som standard, så det virker uten
 * skript. Tittelen er «Treff · 7» med antallet fra `fordeling`. Nøkkelordkortene ligger
 * i to kolonner fra 700 px containerbredde, ellers én.
 */
export function KlassifiseringsGruppe({
  status,
  antall,
  nokkelord,
  lang,
}: {
  status: Klassifisering;
  antall: number;
  nokkelord: NokkelordResultat[];
  lang?: string;
}) {
  const { ikon, navn, flate, kant } = STATUSVISNING[status];
  return (
    <details
      open
      data-status={status}
      className={`group rounded-xl border-2 bg-surface px-4 pt-2 pb-4 @bred:rounded-card @bred:px-[18px] @bred:pb-[18px] ${kant}`}
    >
      <summary className="flex min-h-tap cursor-pointer list-none items-center justify-between gap-3 py-1 text-group-title text-ink [&::-webkit-details-marker]:hidden">
        <span className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className={`inline-grid size-8 shrink-0 place-items-center rounded-full text-[1.0625rem] font-black ${flate}`}
          >
            {ikon}
          </span>
          <h3 className="m-0 text-group-title">
            {navn} · {antall}
          </h3>
        </span>
        <span
          aria-hidden="true"
          className="text-base transition-transform group-[:not([open])]:-rotate-90"
        >
          ▾
        </span>
      </summary>
      <ul className="m-0 mt-2 grid list-none grid-cols-1 gap-3 p-0 @bred:grid-cols-2">
        {nokkelord.map((ord) => (
          <NokkelordKort key={ord.indeks} nokkelord={ord} lang={lang} />
        ))}
      </ul>
    </details>
  );
}
