"use client";

import { useEffect, useRef, useState } from "react";
import { DEMO_TEKST, DemoSkjerm } from "@/components/DemoSkjerm";
import { FeilKort } from "@/components/FeilKort";
import { meldingFor } from "@/lib/meldinger";
import { hentStatus } from "@/lib/status";

type Modus = "ukjent" | "feil" | "demo" | "normal";

/**
 * Analyse-skjermen. Modusen kommer bare fra `GET /api/status`: i demomodus vises
 * Demo-skjermen med testparene; ellers en kort plassholder (feltene kommer i story 2.3).
 * Feiler statuskallet, vet vi ikke modusen, så det vises en feil med «Prøv igjen».
 */
export default function Analyse() {
  const [modus, setModus] = useState<Modus>("ukjent");
  const [forsok, setForsok] = useState(0);
  const overskrift = useRef<HTMLHeadingElement>(null);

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
      <h1 ref={overskrift} tabIndex={-1} className="mt-2 mb-2 text-display-mobil @bred:text-display">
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
      {modus === "demo" && (
        <>
          <p className="m-0 text-lead text-ink-muted">{DEMO_TEKST}</p>
          <DemoSkjerm />
        </>
      )}
      {modus === "normal" && (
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
