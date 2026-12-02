import type { Sitat } from "@/lib/api";
import { harInnhold } from "@/lib/kopiering";

/**
 * Sitat med uthevet treff (DESIGN.md, quote): i «», og delene med `uthevet` som
 * `<mark>` med vekt 900 og 2 px understrek, uten farge eller bakgrunn. Uthevingen
 * kommer bare fra segmentene i API-svaret; frontend søker aldri i teksten (AD-4).
 * Et sitat uten innhold vises ikke (ingen tomme «»).
 */
export function SitatVisning({ sitat, lang }: { sitat: Sitat | null; lang?: string }) {
  if (!harInnhold(sitat)) return null;
  return (
    <p lang={lang} className="m-0 text-quote text-ink [overflow-wrap:anywhere]">
      «
      {sitat.deler.map((del, i) =>
        del.uthevet ? (
          <mark
            key={i}
            className="bg-transparent font-black text-current underline decoration-2 underline-offset-2"
          >
            {del.tekst}
          </mark>
        ) : (
          <span key={i}>{del.tekst}</span>
        ),
      )}
      »
    </p>
  );
}
