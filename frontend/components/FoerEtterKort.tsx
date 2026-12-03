"use client";

import type { NokkelordResultat, OmskrivingUt } from "@/lib/api";
import { omskrivingTekst } from "@/lib/kopiering";
import { KopierKnapp } from "./KopierKnapp";
import { SitatVisning } from "./SitatVisning";

/**
 * Før/etter-kort (EXPERIENCE.md, Før/etter-kort; key-forbedre-mockupen): nøkkelordet som
 * overskrift, sitatet fra CV-en («Fra CV-en», med uthevet treff fra segmentene) ved
 * siden av den omskrevne teksten («Omskrevet») med «Kopier», som bare kopierer den
 * omskrevne teksten (FR-16). Side om side når containeren er minst 700 px, ellers
 * stablet. Alt kommer fra API-svaret etter sitatkontrollen; nøkkelordet slås opp på
 * `indeks`.
 */
export function FoerEtterKort({
  omskriving,
  nokkelord,
  lang,
}: {
  omskriving: OmskrivingUt;
  nokkelord: NokkelordResultat;
  lang?: string;
}) {
  return (
    <li className="mt-[14px] min-w-0 [overflow-wrap:anywhere]">
      <article>
        <h3 lang={lang} className="m-0 mb-[6px] text-item-title text-ink">
          {nokkelord.tekst}
        </h3>
        <div className="grid grid-cols-1 gap-[10px] @bred:grid-cols-2">
          <div className="min-w-0 rounded-md bg-canvas px-[14px] py-3">
            <p className="m-0 mb-1 text-status-label tracking-[0.03em] text-ink-muted">Fra CV-en</p>
            <SitatVisning sitat={omskriving.sitat} lang={lang} />
          </div>
          <div className="flex min-w-0 flex-col rounded-md border-2 border-line-strong bg-surface px-[14px] py-3">
            <p className="m-0 mb-1 text-status-label tracking-[0.03em] text-ink-muted">Omskrevet</p>
            <p lang={lang} className="m-0 font-semibold text-ink">
              {omskriving.omskrevet}
            </p>
            <div className="mt-auto pt-3">
              <KopierKnapp
                etikett="Kopier"
                navn={`Kopier omskrevet tekst for ${nokkelord.tekst}`}
                tekst={() => omskrivingTekst(omskriving)}
              />
            </div>
          </div>
        </div>
      </article>
    </li>
  );
}
