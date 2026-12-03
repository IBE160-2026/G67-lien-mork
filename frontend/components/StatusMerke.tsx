import type { Klassifisering } from "@/lib/api";
import { STATUSVISNING } from "@/lib/statusvisning";

/**
 * Statusmerke (DESIGN.md, status-badge-*): pille med ikon og tekst i statusfargen på
 * `-bg`-flaten. Alltid både ikon og tekst; ikonet er skjult for skjermlesere.
 */
export function StatusMerke({ status, className = "" }: { status: Klassifisering; className?: string }) {
  const { ikon, navn, flate } = STATUSVISNING[status];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-3 py-[2px] text-status-label ${flate} ${className}`}
    >
      <span aria-hidden="true">{ikon}</span> {navn}
    </span>
  );
}
