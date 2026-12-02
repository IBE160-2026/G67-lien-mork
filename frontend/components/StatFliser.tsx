import type { Fordeling } from "@/lib/api";
import { STATUSER, STATUSVISNING } from "@/lib/statusvisning";

/**
 * Tre fliser i én rad, også på 375 px (DESIGN.md, stat-tile-*): stort tall fra
 * `fordeling`, under det ikon og navn. Rekkefølge alltid Treff, Delvis treff, Ikke
 * funnet. Etiketten kan brytes, men avkortes aldri.
 */
export function StatFliser({ fordeling }: { fordeling: Fordeling }) {
  return (
    <ul aria-label="Fordeling" className="m-0 grid list-none grid-cols-3 gap-2 p-0 @bred:gap-3">
      {STATUSER.map((status) => {
        const { ikon, navn, flate } = STATUSVISNING[status];
        return (
          <li key={status} className={`min-w-0 rounded-lg p-3 @bred:p-4 ${flate}`}>
            <span className="block text-stat-number-mobil @bred:text-stat-number">{fordeling[status]}</span>
            <span className="mt-1 block text-status-label [overflow-wrap:break-word]">
              <span aria-hidden="true">{ikon}</span> {navn}
            </span>
          </li>
        );
      })}
    </ul>
  );
}
