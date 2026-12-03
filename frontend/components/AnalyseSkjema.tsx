"use client";

import { useState } from "react";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import { FilSlipp, type LestFil } from "./FilSlipp";
import { InndataSkjema, type FeltOppsett } from "./InndataSkjema";
import { MAKS_ANNONSE } from "./TekstFelt";

const PREFIKS = "analyse";
const LEST_UT = "Dette leste vi ut av PDF-en. Rett det som er feil.";

/**
 * Inndataskjemaet på Analyse i normal modus (FR-1, FR-2, FR-3; EXPERIENCE.md, Analyse og
 * mockups/key-analyse-inndata.html): stillingsannonse først, så CV med filopplasting, og
 * «Analyser». Tekstene står i økten, så de er der fortsatt etter /resultat og tilbake.
 * Den opplastede filen (navn og størrelse) huskes bare mens skjemaet vises; teksten den
 * ga, står i CV-feltet og kan rettes før analysen. Er grensen på 20 kall i timen nådd
 * (`GRENSE_TIME`), viser `InndataSkjema` forklaringen og avslår «Analyser» (NFR-12).
 */
export function AnalyseSkjema() {
  const { tilstand } = useAnalyse();
  const [pdf, setPdf] = useState<LestFil | null>(null);
  // Tømmes CV-feltet, hører ikke filraden og merknaden til teksten lenger.
  if (pdf !== null && tilstand.cv.trim() === "") setPdf(null);
  const lestFil = tilstand.cv.trim() === "" ? null : pdf;

  const felter: readonly FeltOppsett[] = [
    { navn: "annonse", etikett: "Stillingsannonse", hjelp: "Lim inn hele annonsen.", maks: MAKS_ANNONSE },
    {
      navn: "cv",
      etikett: "CV",
      hjelp: "Lim inn CV-en som tekst, eller last opp en PDF.",
      merknad: lestFil ? LEST_UT : null,
      foran: ({ settVerdi, laast, settVenter }) => (
        <FilSlipp
          id={`${PREFIKS}-pdf`}
          feltId={`${PREFIKS}-cv`}
          fil={lestFil}
          cv={tilstand.cv}
          laast={laast}
          vedLeser={settVenter}
          vedLest={(fil, cv) => {
            settVerdi(cv);
            setPdf(fil);
          }}
          vedFjern={() => setPdf(null)}
        />
      ),
    },
  ];

  return (
    <>
      <p className="m-0 text-lead text-ink-muted">Se hvor godt CV-en din treffer en stillingsannonse.</p>
      <InndataSkjema
        prefiks={PREFIKS}
        felter={felter}
        lagForesporsel={() => ({ cv: tilstand.cv, annonse: tilstand.annonse })}
        nyAnalyse={false}
        demomodus={false}
      />
    </>
  );
}
