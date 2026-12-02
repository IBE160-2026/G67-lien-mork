import type { NokkelordResultat } from "@/lib/api";
import { STATUSVISNING } from "@/lib/statusvisning";
import { SitatVisning } from "./SitatVisning";

export const IKKE_FUNNET_TEKST = "Verken nøkkelordet eller noe synonym står i CV-en.";

/**
 * Nøkkelordkort (DESIGN.md, keyword-item): statusmerke med ikon og tekst, nøkkelordet,
 * sitatet fra CV-en og eventuelt notat. Delvis treff viser også synonymet; Ikke funnet
 * viser fast tekst. `lang` settes på det som er på annonsens språk.
 */
export function NokkelordKort({ nokkelord, lang }: { nokkelord: NokkelordResultat; lang?: string }) {
  const { ikon, navn, flate } = STATUSVISNING[nokkelord.klassifisering];
  return (
    <li className="min-w-0 rounded-md bg-canvas px-[14px] py-4">
      <span
        className={`mb-2 inline-flex items-center gap-1 rounded-full px-3 py-[2px] text-status-label ${flate}`}
      >
        <span aria-hidden="true">{ikon}</span> {navn}
      </span>
      <h4 lang={lang} className="m-0 mb-1 text-item-title text-ink [overflow-wrap:anywhere]">
        {nokkelord.tekst}
      </h4>
      {nokkelord.klassifisering !== "ikke_funnet" && (
        <SitatVisning sitat={nokkelord.sitat} lang={lang} />
      )}
      {nokkelord.klassifisering === "delvis_treff" && nokkelord.synonym && (
        <p className="m-0 mt-1 text-note text-ink-muted [overflow-wrap:anywhere]">
          Synonym: «<span lang={lang}>{nokkelord.synonym}</span>»
        </p>
      )}
      {nokkelord.klassifisering === "ikke_funnet" && (
        <p className="m-0 mt-1 text-note text-ink-muted">{IKKE_FUNNET_TEKST}</p>
      )}
    </li>
  );
}
