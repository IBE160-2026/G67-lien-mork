"use client";

// Kjører én generering i trinn 2 fra Forbedre: vakt mot dobbel innsending, feil som kan
// prøves på nytt med samme forespørsel, og `trinn2_fullfort` ved suksess. Ingenting fra
// svaret vises før det er lagret i økten, og svaret er alltid kontrollert av tjeneren
// (sitatkontrollen) før det kommer hit (FR-15).
import { useCallback, useEffect, useRef, useState } from "react";
import { useAnalyse } from "./AnalyseKontekst";
import { postForbedre, type ForbedreForesporsel } from "./api";
import type { Feil } from "./meldinger";
import { TIDSAVBRUDD_MS } from "./useAnalyseKjoring";

const TIDSAVBRUDD: Feil = { kode: "TIDSAVBRUDD", felt: null, detaljer: null };

export function useForbedreKjoring() {
  const { send } = useAnalyse();
  const [kjorer, setKjorer] = useState(false);
  const [feil, setFeil] = useState<Feil[] | null>(null);
  // Ref i tillegg til tilstand, så to raske klikk aldri gir to kall (og to genereringer).
  const opptatt = useRef(false);
  const sist = useRef<ForbedreForesporsel | null>(null);
  const avmontering = useRef<AbortController | null>(null);

  useEffect(() => {
    const kontroller = new AbortController();
    avmontering.current = kontroller;
    return () => kontroller.abort();
  }, []);

  const start = useCallback(
    async (body: ForbedreForesporsel): Promise<boolean> => {
      const avmontert = avmontering.current?.signal;
      if (opptatt.current || !avmontert || avmontert.aborted) return false;
      opptatt.current = true;
      sist.current = body;
      setFeil(null);
      setKjorer(true);
      const tidsavbrudd = AbortSignal.timeout(TIDSAVBRUDD_MS);
      try {
        const svar = await postForbedre(body, AbortSignal.any([avmontert, tidsavbrudd]));
        if (avmontert.aborted) return false;
        if (tidsavbrudd.aborted) {
          setFeil([TIDSAVBRUDD]);
        } else if (svar.ok) {
          send({ type: "trinn2_fullfort", trinn2: svar.data });
          return true;
        } else {
          setFeil(svar.feil);
        }
        return false;
      } finally {
        if (!avmontert.aborted) {
          opptatt.current = false;
          setKjorer(false);
        }
      }
    },
    [send],
  );

  const provIgjen = useCallback(async () => {
    return sist.current ? start(sist.current) : false;
  }, [start]);

  return { kjorer, feil, start, provIgjen };
}
