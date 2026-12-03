"use client";

import type { BrevutkastUt } from "@/lib/api";
import { brevutkastTekst } from "@/lib/kopiering";
import { ByggerPa, Setninger } from "./Brevdisposisjon";
import { KiPille } from "./KiPille";
import { KopierKnapp } from "./KopierKnapp";

/**
 * Utkast til søknadsbrev (EXPERIENCE.md, Brevdisposisjon/søknadsbrevutkast;
 * key-forbedre-mockupen): ett avsnitt per flate, hvert fulgt av «Bygger på: «…»» med
 * sitatene fra CV-en. Setninger med `markert_nokkelord` vises som `MarkertSetning` (FR-14).
 * «Kopier» kopierer hele utkastet som ren tekst: avsnittene skilt med en tom linje, uten
 * «Bygger på», ⚠ eller forklaring (FR-16).
 */
export function Brevutkast({ utkast, lang }: { utkast: BrevutkastUt; lang?: string }) {
  return (
    <section
      aria-labelledby="brevutkast-tittel"
      className="mt-4 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <h2 id="brevutkast-tittel" className="m-0 text-group-title text-ink">
            Utkast til søknadsbrev
          </h2>
          <KiPille />
        </div>
        <KopierKnapp
          etikett="Kopier"
          navn="Kopier søknadsbrevutkastet"
          tekst={() => brevutkastTekst(utkast)}
        />
      </div>
      <ol aria-label="Avsnitt" className="m-0 mt-1 list-none p-0">
        {utkast.avsnitt.map((avsnitt, i) => (
          <li key={i} className="mt-[10px] rounded-md bg-canvas px-[14px] py-3 [overflow-wrap:anywhere]">
            <p className="m-0">
              <Setninger setninger={avsnitt.setninger} lang={lang} />
            </p>
            <div className="mt-[6px]">
              <ByggerPa sitater={avsnitt.sitater} lang={lang} />
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
