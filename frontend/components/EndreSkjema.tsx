"use client";

import Link from "next/link";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import type { AnalyseForesporsel, AnalyseResultat } from "@/lib/api";
import { nokkelordTekster } from "@/lib/endring";
import { InndataSkjema } from "./InndataSkjema";
import { MAKS_ANNONSE } from "./TekstFelt";

/**
 * Skjemaet for «Endre CV og analyser på nytt» (FR-10, FR-26; EXPERIENCE.md, Interaction
 * Primitives: Endre og analysere på nytt). Bygger på det felles `InndataSkjema`; CV-en står
 * først. `annonse_endret` tømmer tokenet. Så lenge tokenet finnes (samme annonse), sendes
 * nøkkelordene, tokenet og den forrige CV-en med, slik at API-et kan gi `endring`; ellers
 * sendes bare CV og annonse, og nye nøkkelord hentes.
 */
export function EndreSkjema({ resultat, demomodus }: { resultat: AnalyseResultat; demomodus: boolean }) {
  const { tilstand } = useAnalyse();
  const lang = resultat.sprak === "en" ? "en" : undefined;

  function lagForesporsel(): AnalyseForesporsel {
    const body: AnalyseForesporsel = { cv: tilstand.cv, annonse: tilstand.annonse };
    if (tilstand.nokkelord_token) {
      body.nokkelord = nokkelordTekster(resultat);
      body.nokkelord_token = tilstand.nokkelord_token;
      body.forrige_cv = resultat.cv;
    }
    return body;
  }

  return (
    <InndataSkjema
      prefiks="endre"
      felter={[
        { navn: "cv", etikett: "CV", hjelp: "Gjør endringene i CV-en, og analyser på nytt.", lang },
        {
          navn: "annonse",
          etikett: "Stillingsannonse",
          hjelp: "Endrer du annonsen, hentes nye nøkkelord.",
          maks: MAKS_ANNONSE,
          lang,
        },
      ]}
      lagForesporsel={lagForesporsel}
      nyAnalyse
      demomodus={demomodus}
      forKnappen={
        <p aria-live="polite" className="m-0 font-extrabold text-ink" data-testid="nokkelord-status">
          {tilstand.nokkelord_token ? "Samme nøkkelord som sist" : "Annonsen er endret, så nye nøkkelord hentes"}
        </p>
      }
      vedKnappen={
        demomodus && (
          <Link
            href="/"
            className="inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent no-underline"
          >
            Velg et annet testpar
          </Link>
        )
      }
    />
  );
}
