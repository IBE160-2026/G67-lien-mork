// Filstørrelse slik filraden for PDF-opplastingen viser den (DESIGN.md, file-drop).

const KB = 1024;
const MB = 1024 * 1024;
const DESIMAL = new Intl.NumberFormat("nb-NO", { maximumFractionDigits: 1 });

/** «84 kB» eller «1,2 MB». */
export function visStorrelse(byte: number): string {
  if (byte < MB - KB / 2) return `${Math.max(1, Math.round(byte / KB))} kB`;
  return `${DESIMAL.format(byte / MB)} MB`;
}
