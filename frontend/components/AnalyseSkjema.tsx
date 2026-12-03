"use client";

import { useAnalyse } from "@/lib/AnalyseKontekst";
import { InndataSkjema, type FeltOppsett } from "./InndataSkjema";
import { MAKS_ANNONSE } from "./TekstFelt";

const FELTER: readonly FeltOppsett[] = [
  { navn: "annonse", etikett: "Stillingsannonse", hjelp: "Lim inn hele annonsen.", maks: MAKS_ANNONSE },
  // Filopplastingen (story 2.4) settes inn som `foran` på CV-feltet, mellom hjelpeteksten og feltet.
  { navn: "cv", etikett: "CV", hjelp: "Lim inn CV-en som tekst, eller last opp en PDF." },
];

/**
 * Inndataskjemaet på Analyse i normal modus (FR-1, FR-3; EXPERIENCE.md, Analyse og
 * mockups/key-analyse-inndata.html): stillingsannonse først, så CV, og «Analyser».
 * Tekstene står i økten, så de er der fortsatt etter /resultat og tilbake.
 */
export function AnalyseSkjema() {
  const { tilstand } = useAnalyse();
  return (
    <>
      <p className="m-0 text-lead text-ink-muted">Se hvor godt CV-en din treffer en stillingsannonse.</p>
      <InndataSkjema
        prefiks="analyse"
        felter={FELTER}
        lagForesporsel={() => ({ cv: tilstand.cv, annonse: tilstand.annonse })}
        nyAnalyse={false}
        demomodus={false}
      />
    </>
  );
}
