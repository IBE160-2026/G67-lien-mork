import type { NokkelordResultat } from "@/lib/api";
import { sporsmalTekst } from "@/lib/meldinger";
import { StatusMerke } from "./StatusMerke";

/**
 * Spørsmål for et nøkkelord som er Ikke funnet (FR-12; EXPERIENCE.md, Forslagskort).
 * Spørsmålet lages av kode (`core/sporsmal.py`) og teksten står i `meldinger.ts`, på
 * CV-ens språk. Ingen «Kopier»: det er ingen tekst å kopiere.
 */
export function SporsmalKort({ nokkelord, sprak }: { nokkelord: NokkelordResultat; sprak: "nb" | "en" }) {
  const lang = sprak === "en" ? "en" : undefined;
  return (
    <li className="min-w-0 rounded-md bg-canvas px-[14px] py-3 [overflow-wrap:anywhere]">
      <article>
        <StatusMerke status="ikke_funnet" />
        <h3 lang={lang} className="m-0 mt-2 mb-1 text-item-title text-ink">
          {nokkelord.tekst}
        </h3>
        <p lang={lang} className="m-0 text-[0.9375rem] font-semibold text-ink">
          {sporsmalTekst(nokkelord.tekst, sprak)}
        </p>
      </article>
    </li>
  );
}
