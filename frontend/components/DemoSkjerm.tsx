"use client";

import { useCallback, useEffect, useState } from "react";
import { hentTestpar, type TestparSvar } from "@/lib/api";
import { meldingFor, tolkFeilsvar, type Feil } from "@/lib/meldinger";
import { useAnalyseKjoring } from "@/lib/useAnalyseKjoring";
import { FeilKort } from "./FeilKort";
import { FremdriftKort } from "./FremdriftKort";
import { TestparKort } from "./TestparKort";

export const DEMO_TEKST = "I demomodus kan du bare analysere testparene. Velg et av dem.";

type Liste =
  | { tilstand: "laster" }
  | { tilstand: "feil"; feil: Feil[] }
  | { tilstand: "klar"; testpar: TestparSvar[] };

/**
 * Demo-skjermen (EXPERIENCE.md, Demo): fem testpar i stedet for inndatafeltene.
 * Et valgt par analyseres med `POST /api/analyse` akkurat som i normal modus.
 */
export function DemoSkjerm() {
  const [liste, setListe] = useState<Liste>({ tilstand: "laster" });
  const [forsok, setForsok] = useState(0);
  const [valgtId, setValgtId] = useState<string | null>(null);
  const { kjorer, feil, start, provIgjen } = useAnalyseKjoring();

  useEffect(() => {
    const avbryt = new AbortController();
    hentTestpar(avbryt.signal).then((svar) => {
      if (avbryt.signal.aborted) return;
      if (!svar.ok) {
        setListe({ tilstand: "feil", feil: svar.feil });
      } else if (svar.data.length === 0) {
        // Demomodus skal alltid ha testpar; en tom liste er en feil hos oss.
        setListe({ tilstand: "feil", feil: tolkFeilsvar(null) });
      } else {
        const testpar = [...svar.data].sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
        setListe({ tilstand: "klar", testpar });
      }
    });
    return () => avbryt.abort();
  }, [forsok]);

  const velg = useCallback(
    (par: TestparSvar) => {
      if (kjorer) return;
      setValgtId(par.id);
      void start({ cv: par.cv, annonse: par.annonse });
    },
    [kjorer, start],
  );

  if (liste.tilstand === "laster") {
    return <p className="m-0 mt-5 text-ink-muted">Henter testparene…</p>;
  }

  if (liste.tilstand === "feil") {
    return (
      <div className="mt-5">
        <FeilKort
          melding={meldingFor(liste.feil[0])}
          vedHandling={() => {
            setListe({ tilstand: "laster" });
            setForsok((n) => n + 1);
          }}
        />
      </div>
    );
  }

  return (
    <ul aria-label="Testpar" className="m-0 mt-5 grid list-none grid-cols-1 gap-4 p-0 @bred:grid-cols-2">
      {liste.testpar.map((par) => {
        const valgt = par.id === valgtId;
        const kortId = `testpar-${par.id}`;
        const tilstandId = `${kortId}-tilstand`;
        const visFremdrift = valgt && kjorer;
        const visFeil = valgt && !kjorer && feil !== null;
        return (
          <li key={par.id} className="flex flex-col gap-3">
            <TestparKort
              id={kortId}
              par={par}
              valgt={valgt}
              analyserer={visFremdrift}
              opptatt={kjorer}
              beskrivelse={visFremdrift || visFeil ? tilstandId : undefined}
              vedValg={() => velg(par)}
            />
            {visFremdrift && <FremdriftKort id={tilstandId} demomodus />}
            {visFeil && (
              <FeilKort
                id={tilstandId}
                melding={meldingFor(feil[0])}
                vedHandling={() => {
                  // Feilkortet forsvinner; fokus til det valgte kortet i stedet for <body>.
                  document.getElementById(kortId)?.focus();
                  provIgjen();
                }}
              />
            )}
          </li>
        );
      })}
    </ul>
  );
}
