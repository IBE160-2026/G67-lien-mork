"use client";

import type { AnalyseResultat } from "@/lib/api";
import { gapanalyseTekst, gapNokkelord, harInnhold, sitatTekst } from "@/lib/kopiering";
import { KopierKnapp } from "./KopierKnapp";
import { TilstandsKort } from "./TilstandsKort";

/**
 * Gapanalysen (EXPERIENCE.md, Gapanalyse-kort; FR-8, FR-16): nummerert liste i
 * `gap`-rekkefølgen med annonseutdraget, og «Kopier gapanalysen». Uten gap vises
 * suksesskortet i stedet.
 */
export function GapKort({ resultat }: { resultat: AnalyseResultat }) {
  const lang = resultat.sprak === "en" ? "en" : undefined;
  const nokkelord = gapNokkelord(resultat);

  // Suksesskortet bare når API-et sier at det ikke er gap.
  if (resultat.gap.length === 0) {
    return (
      <TilstandsKort variant="suksess">
        <p className="m-0">
          <b className="font-black">
            <span aria-hidden="true">✓</span> Ingen gap.
          </b>{" "}
          Alle nøkkelordene fra stillingsannonsen er funnet i CV-en.
        </p>
      </TilstandsKort>
    );
  }

  return (
    <section
      aria-labelledby="gapanalyse-tittel"
      className="rounded-xl border-2 border-gap bg-surface p-5 @bred:rounded-card @bred:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="gapanalyse-tittel" className="m-0 text-group-title text-ink">
          Gapanalyse: dette mangler i CV-en
        </h2>
        <KopierKnapp etikett="Kopier gapanalysen" tekst={() => gapanalyseTekst(resultat)} />
      </div>
      <ol className="m-0 mt-2 list-decimal pl-[26px]">
        {nokkelord.map((ord, i) => (
          <li key={`${i}-${ord.indeks}`} className="py-2 font-bold [overflow-wrap:anywhere]">
            <span lang={lang}>{ord.tekst}</span>
            {harInnhold(ord.annonse_sitat) && (
              <span className="block text-quote text-ink-muted">
                Annonsen: «<span lang={lang}>{sitatTekst(ord.annonse_sitat)}</span>»
              </span>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}
