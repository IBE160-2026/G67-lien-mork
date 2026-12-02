"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { DEMO_TEKST, DemoSkjerm } from "@/components/DemoSkjerm";
import { EndreSkjema } from "@/components/EndreSkjema";
import { FeilKort } from "@/components/FeilKort";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import { meldingFor } from "@/lib/meldinger";
import { hentStatus } from "@/lib/status";

type Modus = "ukjent" | "feil" | "demo" | "normal";

const OVERSKRIFT_KLASSER = "mt-2 mb-2 text-display-mobil @bred:text-display";

/**
 * Analyse-skjermen. Modusen kommer bare fra `GET /api/status`: i demomodus vises
 * Demo-skjermen med testparene; ellers en kort plassholder (feltene kommer i story 2.3).
 * Med `?endre=1` og et resultat i økten vises skjemaet for å endre CV-en og analysere
 * på nytt (FR-10, FR-26); uten resultat (f.eks. etter ny innlasting) vises vanlig Analyse.
 * Feiler statuskallet, vet vi ikke modusen, så det vises en feil med «Prøv igjen».
 */
export default function Analyse() {
  return (
    <Suspense
      fallback={
        <>
          <h1 className={OVERSKRIFT_KLASSER}>Analyse</h1>
          <p className="m-0 text-ink-muted">Laster …</p>
        </>
      }
    >
      <AnalyseInnhold />
    </Suspense>
  );
}

function AnalyseInnhold() {
  const [modus, setModus] = useState<Modus>("ukjent");
  const [forsok, setForsok] = useState(0);
  const overskrift = useRef<HTMLHeadingElement>(null);
  const { tilstand } = useAnalyse();
  const resultat = tilstand.resultat;
  const endre = useSearchParams().get("endre") === "1" && resultat !== null;
  const forrigeEndre = useRef(endre);

  // «Velg et annet testpar» bytter innhold uten å bytte sti; da får overskriften fokus.
  useEffect(() => {
    if (forrigeEndre.current && !endre) overskrift.current?.focus();
    forrigeEndre.current = endre;
  }, [endre]);

  useEffect(() => {
    const avbryt = new AbortController();
    hentStatus(avbryt.signal).then((status) => {
      if (avbryt.signal.aborted) return;
      setModus(status === null ? "feil" : status.demomodus ? "demo" : "normal");
    });
    return () => avbryt.abort();
  }, [forsok]);

  return (
    <>
      <h1 ref={overskrift} tabIndex={-1} className={OVERSKRIFT_KLASSER}>
        Analyse
      </h1>
      {modus === "ukjent" && <p className="m-0 text-ink-muted">Laster …</p>}
      {modus === "feil" && (
        <FeilKort
          melding={meldingFor({ kode: "INTERN_FEIL" })}
          vedHandling={() => {
            // Feilkortet forsvinner; fokus til overskriften i stedet for <body>.
            overskrift.current?.focus();
            setModus("ukjent");
            setForsok((n) => n + 1);
          }}
        />
      )}
      {endre && resultat && (modus === "demo" || modus === "normal") && (
        <EndreSkjema resultat={resultat} demomodus={modus === "demo"} />
      )}
      {!endre && modus === "demo" && (
        <>
          <p className="m-0 text-lead text-ink-muted">{DEMO_TEKST}</p>
          <DemoSkjerm />
        </>
      )}
      {!endre && modus === "normal" && (
        <>
          <p className="m-0 text-lead text-ink-muted">
            Se hvor godt CV-en din treffer en stillingsannonse.
          </p>
          <p className="m-0 mt-5">Feltene for stillingsannonse og CV kommer snart.</p>
        </>
      )}
    </>
  );
}
