"use client";

import type { ForslagUt, NokkelordResultat } from "@/lib/api";
import { forslagTekst } from "@/lib/kopiering";
import { KopierKnapp } from "./KopierKnapp";
import { SitatVisning } from "./SitatVisning";
import { StatusMerke } from "./StatusMerke";

/**
 * Forslagskort (EXPERIENCE.md, Forslagskort; key-forbedre-mockupen): statusmerke,
 * nøkkelordet, sitatet fra CV-en med uthevet treff, rådet og «Kopier» (FR-16), som bare
 * kopierer rådet. Alt kommer fra API-svaret etter sitatkontrollen; nøkkelordet slås opp
 * på `indeks`.
 */
export function ForslagKort({
  forslag,
  nokkelord,
  lang,
}: {
  forslag: ForslagUt;
  nokkelord: NokkelordResultat;
  lang?: string;
}) {
  return (
    <li className="min-w-0 rounded-md bg-canvas px-[14px] py-3 [overflow-wrap:anywhere]">
      <article className="flex h-full flex-col">
        <StatusMerke status={nokkelord.klassifisering} />
        <h3 lang={lang} className="m-0 mt-2 mb-1 text-item-title text-ink">
          {nokkelord.tekst}
        </h3>
        <SitatVisning sitat={forslag.sitat} lang={lang} />
        <p lang={lang} className="m-0 mt-2 text-[0.9375rem] font-semibold text-ink">
          {forslag.rad}
        </p>
        <div className="mt-auto pt-3">
          <KopierKnapp
            etikett="Kopier"
            navn={`Kopier rådet for ${nokkelord.tekst}`}
            tekst={() => forslagTekst(forslag)}
          />
        </div>
      </article>
    </li>
  );
}
