import { markertSetningTekst } from "@/lib/meldinger";

/**
 * En setning som nevner et nøkkelord som er Ikke funnet (FR-14; DESIGN.md,
 * flagged-sentence; key-forbedre-mockupen): kant i `partial`, setningen, og under den
 * forklaringen på `partial`-flaten med ⚠ foran. Nøkkelordet kommer fra
 * `markert_nokkelord` i API-svaret; frontend søker aldri i teksten (AD-4).
 */
export function MarkertSetning({
  tekst,
  nokkelord,
  lang,
}: {
  tekst: string;
  nokkelord: string;
  lang?: string;
}) {
  return (
    <span className="mt-2 block rounded-md border-2 border-partial px-3 py-2">
      <span lang={lang} className="block">
        {tekst}
      </span>
      <span className="mt-2 flex items-start gap-2 rounded-sm bg-partial-bg px-3 py-2 text-quote font-extrabold text-partial">
        <span aria-hidden="true">⚠</span>
        <span>{markertSetningTekst(nokkelord)}</span>
      </span>
    </span>
  );
}
