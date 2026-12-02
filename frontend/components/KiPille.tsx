/**
 * «✦ KI» (DESIGN.md, pill-ki): stiplet kant, accent-tekst. Betyr: laget av
 * språkmodellen. Ikke interaktiv; skjermlesere får «Laget av språkmodellen (KI)».
 */
export function KiPille() {
  return (
    <span className="inline-flex shrink-0 items-center rounded-full border-2 border-dashed border-accent px-3 py-[2px] text-pill-label whitespace-nowrap text-accent">
      <span aria-hidden="true">✦ KI</span>
      <span className="sr-only">Laget av språkmodellen (KI)</span>
    </span>
  );
}
