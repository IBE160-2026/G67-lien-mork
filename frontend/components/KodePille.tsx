/**
 * «Kode» (DESIGN.md, pill-kode): heldekkende accent med on-accent-tekst. Betyr:
 * regnet ut av vanlig kode. Ikke interaktiv; skjermlesere får «Regnet ut av vanlig kode».
 */
export function KodePille() {
  return (
    <span className="inline-flex shrink-0 items-center rounded-full border-2 border-solid border-accent bg-accent px-3 py-[2px] text-pill-label whitespace-nowrap text-on-accent">
      <span aria-hidden="true">Kode</span>
      <span className="sr-only">Regnet ut av vanlig kode</span>
    </span>
  );
}
