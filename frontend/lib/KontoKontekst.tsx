"use client";

// Hvem som er innlogget (FR-18, AD-13). Hentes fra `GET /api/konto/meg` når rot-layouten
// lastes og når fanen blir synlig igjen (utlogging i en annen fane), og settes etter
// innlogging og utlogging. Bare e-posten holdes her; tokenet ligger i en httpOnly-cookie
// som frontend aldri ser. Ingen nettleserlagring.
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { hentMeg, loggUt, type InnloggetKonto } from "./konto";
import type { Feil } from "./meldinger";

/** Pausen før ett nytt forsøk når `/meg` feiler med noe annet enn `IKKE_INNLOGGET`. */
export const MEG_PAUSE_MS = 1000;

interface KontoKontekstVerdi {
  /** Den innloggede kontoen, eller null når ingen er innlogget (eller før svaret er kommet). */
  konto: InnloggetKonto | null;
  /**
   * Om vi vet hvem som er innlogget. Før det viser menyen og fanelinjen verken «Logg inn»
   * eller «Logg ut», så ingen ser «Logg inn» et øyeblikk når de er innlogget.
   */
  lastet: boolean;
  /** Setter kontoen etter innlogging (`konto`) eller utlogging (`null`). */
  settKonto: (konto: InnloggetKonto | null) => void;
}

const Kontekst = createContext<KontoKontekstVerdi | null>(null);

function vent(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((los) => {
    const tidtaker = setTimeout(los, ms);
    signal.addEventListener("abort", () => {
      clearTimeout(tidtaker);
      los();
    });
  });
}

/**
 * Hvem som er innlogget: kontoen, `null` (bare ved `IKKE_INNLOGGET`), eller `undefined` når
 * det ikke kunne avgjøres. Andre feil prøves én gang til etter en kort pause.
 */
export async function hentInnlogget(signal: AbortSignal): Promise<InnloggetKonto | null | undefined> {
  for (let forsok = 1; ; forsok++) {
    const svar = await hentMeg(signal);
    if (signal.aborted) return undefined;
    if (svar.ok) return svar.data;
    if (svar.feil.some((f) => f.kode === "IKKE_INNLOGGET")) return null;
    if (forsok === 2) return undefined;
    await vent(MEG_PAUSE_MS, signal);
    if (signal.aborted) return undefined;
  }
}

export function KontoKontekst({ children }: { children: ReactNode }) {
  const [konto, setKonto] = useState<InnloggetKonto | null>(null);
  const [lastet, setLastet] = useState(false);
  // Teller opp ved hver innlogging/utlogging her, så et eldre `/meg`-svar ikke overstyrer den.
  const versjon = useRef(0);

  useEffect(() => {
    let avbryt = new AbortController();

    const hent = () => {
      avbryt.abort();
      avbryt = new AbortController();
      const signal = avbryt.signal;
      const start = versjon.current;
      void hentInnlogget(signal).then((resultat) => {
        if (signal.aborted || versjon.current !== start) return;
        // Kunne ikke avgjøres: behold det vi vet (null før første svar).
        if (resultat !== undefined) setKonto(resultat);
        setLastet(true);
      });
    };

    const vedSynlighet = () => {
      if (document.visibilityState === "visible") hent();
    };

    hent();
    document.addEventListener("visibilitychange", vedSynlighet);
    return () => {
      avbryt.abort();
      document.removeEventListener("visibilitychange", vedSynlighet);
    };
  }, []);

  const settKonto = useCallback((ny: InnloggetKonto | null) => {
    versjon.current += 1;
    setKonto(ny);
    setLastet(true);
  }, []);

  const verdi = useMemo(() => ({ konto, lastet, settKonto }), [konto, lastet, settKonto]);
  return <Kontekst.Provider value={verdi}>{children}</Kontekst.Provider>;
}

/** Kontoen og `settKonto`. Må brukes inne i `KontoKontekst`. */
export function useKonto(): KontoKontekstVerdi {
  const verdi = useContext(Kontekst);
  if (!verdi) throw new Error("useKonto må brukes inne i KontoKontekst");
  return verdi;
}

/**
 * Utlogging for menyen og Logg inn: `loggUtNa()` gir `true` når cookien er slettet og
 * kontoen er satt til `null`. Et nytt trykk mens kallet går, gjør ingenting (ref, ikke
 * tilstand). Kallet avbrytes når komponenten forsvinner. `feil` er feilen fra siste forsøk.
 */
export function useLoggUt() {
  const { settKonto } = useKonto();
  const [feil, setFeil] = useState<Feil | null>(null);
  const [loggerUt, setLoggerUt] = useState(false);
  const pagar = useRef(false);
  const avbryt = useRef<AbortController | null>(null);

  useEffect(() => () => avbryt.current?.abort(), []);

  const loggUtNa = useCallback(async (): Promise<boolean> => {
    if (pagar.current) return false;
    pagar.current = true;
    setLoggerUt(true);
    setFeil(null);
    const kontroll = new AbortController();
    avbryt.current = kontroll;
    const svar = await loggUt(kontroll.signal);
    pagar.current = false;
    if (kontroll.signal.aborted) return false;
    setLoggerUt(false);
    if (!svar.ok) {
      setFeil(svar.feil[0]);
      return false;
    }
    settKonto(null);
    return true;
  }, [settKonto]);

  const nullstillFeil = useCallback(() => setFeil(null), []);

  return { loggUtNa, loggerUt, feil, nullstillFeil };
}
