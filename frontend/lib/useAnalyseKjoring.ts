"use client";

// Kjører én analyse fra en klientkomponent: vakt mot dobbel innsending, feil som
// kan prøves på nytt med samme forespørsel, og `analyse_fullfort` + navigasjon til
// /resultat ved suksess (eller `til`, f.eks. /forbedre fra demolåsen). Brukes av
// Demo-skjermen, skjemaene og demolåsen på Forbedre.
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useAnalyse } from "./AnalyseKontekst";
import { postAnalyse, type AnalyseForesporsel } from "./api";
import type { Feil } from "./meldinger";

/** Litt over proxyTimeout i next.config.ts (90 s), så serverens egen feil normalt kommer først. */
export const TIDSAVBRUDD_MS = 95_000;

const RESULTAT_STI = "/resultat";

const TIDSAVBRUDD: Feil = { kode: "TIDSAVBRUDD", felt: null, detaljer: null };

export function useAnalyseKjoring() {
  const { send } = useAnalyse();
  const router = useRouter();
  const [kjorer, setKjorer] = useState(false);
  const [feil, setFeil] = useState<Feil[] | null>(null);
  // Ref i tillegg til tilstand, så to raske klikk aldri gir to kall.
  const opptatt = useRef(false);
  const sist = useRef<{ body: AnalyseForesporsel; nyAnalyse: boolean; til: string } | null>(null);
  // Avbrytes når komponenten fjernes; da ignoreres svaret.
  const avmontering = useRef<AbortController | null>(null);

  useEffect(() => {
    const kontroller = new AbortController();
    avmontering.current = kontroller;
    return () => kontroller.abort();
  }, []);

  const start = useCallback(
    async (
      body: AnalyseForesporsel,
      { nyAnalyse = false, til = RESULTAT_STI }: { nyAnalyse?: boolean; til?: string } = {},
    ) => {
      const avmontert = avmontering.current?.signal;
      if (opptatt.current || !avmontert || avmontert.aborted) return;
      opptatt.current = true;
      sist.current = { body, nyAnalyse, til };
      setFeil(null);
      setKjorer(true);
      const tidsavbrudd = AbortSignal.timeout(TIDSAVBRUDD_MS);
      try {
        const svar = await postAnalyse(body, AbortSignal.any([avmontert, tidsavbrudd]));
        if (avmontert.aborted) return;
        if (tidsavbrudd.aborted) {
          setFeil([TIDSAVBRUDD]);
        } else if (svar.ok) {
          send({ type: "analyse_fullfort", resultat: svar.data, ny_analyse: nyAnalyse });
          router.push(til);
        } else {
          setFeil(svar.feil);
        }
      } finally {
        if (!avmontert.aborted) {
          opptatt.current = false;
          setKjorer(false);
        }
      }
    },
    [send, router],
  );

  const provIgjen = useCallback(() => {
    if (sist.current) {
      const { body, nyAnalyse, til } = sist.current;
      void start(body, { nyAnalyse, til });
    }
  }, [start]);

  return { kjorer, feil, start, provIgjen };
}
