"use client";

// Økten (AD-9): lever bare i nettleserens minne, i denne konteksten i rot-layouten.
// Tilstanden endres bare gjennom `analyseReducer` med navngitte handlinger. Ingenting
// herfra skrives til localStorage, sessionStorage, cookies eller IndexedDB; en ny
// innlasting av siden avslutter økten.
import { createContext, useContext, useReducer, type Dispatch, type ReactNode } from "react";
import type { AnalyseResultat, ForbedreSvar } from "./api";

export interface AnalyseTilstand {
  /** Stillingsannonsen slik den står i økten (kanonisk tekst etter en analyse). */
  annonse: string;
  /** CV-en slik den står i økten. */
  cv: string;
  /** Siste analyseresultat, eller null før første analyse. */
  resultat: AnalyseResultat | null;
  /** Token for å gjenbruke nøkkelordene så lenge annonsen er uendret. */
  nokkelord_token: string | null;
  /** Siste svar fra trinn 2 (`POST /api/forbedre`) for dette analyseresultatet. */
  trinn2: ForbedreSvar | null;
  /**
   * Om tjeneren har svart `GRENSE_TRINN2` for denne analysen (NFR-12). Settes bare av
   * svaret fra API-et, aldri ved telling i klienten; tømmes bare av `cv_endret`,
   * `annonse_endret` og `nullstill`.
   */
  trinn2_grense: boolean;
  /** Om KI-informasjonen før første generering (FR-11) er vist og bekreftet. */
  ki_info_vist: boolean;
  /** Id-en til den lagrede analysen etter «Lagre» (Epic 4). */
  analyse_id: string | null;
  /** Id-en til den lagrede CV-en etter «Lagre»; sendes med neste lagring (AD-19). */
  lagret_cv_id: string | null;
  /** E-posten til kontoen id-ene over tilhører; for en annen konto gjelder de ikke. */
  lagret_for: string | null;
  /** Resultatet før det siste, når det finnes. */
  forrige: AnalyseResultat | null;
  /** Om siste resultat kom fra «Endre CV og analyser på nytt» (FR-10). */
  ny_analyse: boolean;
}

export type AnalyseHandling =
  | { type: "analyse_fullfort"; resultat: AnalyseResultat; ny_analyse?: boolean }
  | {
      type: "cv_endret";
      cv: string;
      /**
       * Når teksten er en lagret CV (Historikk, «Analyser lagret CV mot ny annonse»): id-en
       * og kontoen den tilhører, så neste lagring gjenbruker CV-en i stedet for å lage en ny.
       * Sendes bare med lagringen, aldri i trinn 1 eller 2 (AD-19).
       */
      lagret_cv?: { id: string; konto: string };
    }
  | { type: "annonse_endret"; annonse: string }
  | { type: "trinn2_fullfort"; trinn2: ForbedreSvar }
  | { type: "trinn2_grense_nadd" }
  | { type: "ki_info_bekreftet" }
  | { type: "lagret"; analyse_id: string; lagret_cv_id: string; konto: string }
  | { type: "lagring_glemt" }
  | { type: "nullstill" };

export const STARTTILSTAND: AnalyseTilstand = {
  annonse: "",
  cv: "",
  resultat: null,
  nokkelord_token: null,
  trinn2: null,
  trinn2_grense: false,
  ki_info_vist: false,
  analyse_id: null,
  lagret_cv_id: null,
  lagret_for: null,
  forrige: null,
  ny_analyse: false,
};

/** Den rene reduseringen for økten. Eneste måte tilstanden endres på. */
export function analyseReducer(tilstand: AnalyseTilstand, handling: AnalyseHandling): AnalyseTilstand {
  switch (handling.type) {
    case "analyse_fullfort":
      return {
        ...tilstand,
        // API-et gir tilbake de kanoniske tekstene; økten bruker dem videre.
        annonse: handling.resultat.annonse,
        cv: handling.resultat.cv,
        resultat: handling.resultat,
        nokkelord_token: handling.resultat.nokkelord_token,
        forrige: tilstand.resultat,
        ny_analyse: handling.ny_analyse ?? false,
        // Et nytt resultat har verken trinn 2-svar eller lagring ennå.
        trinn2: null,
        // `trinn2_grense` står: grensen gjelder annonse + CV hos tjeneren, og bare
        // `cv_endret`/`annonse_endret` sier at de er endret (ingen tekstsammenligning her).
        analyse_id: null,
      };
    case "cv_endret":
      return {
        ...tilstand,
        cv: handling.cv,
        trinn2: null,
        trinn2_grense: false,
        analyse_id: null,
        lagret_cv_id: handling.lagret_cv?.id ?? null,
        lagret_for: handling.lagret_cv?.konto ?? null,
      };
    case "annonse_endret":
      return {
        ...tilstand,
        annonse: handling.annonse,
        trinn2: null,
        trinn2_grense: false,
        analyse_id: null,
        nokkelord_token: null,
      };
    case "trinn2_fullfort":
      return { ...tilstand, trinn2: handling.trinn2 };
    case "trinn2_grense_nadd":
      return { ...tilstand, trinn2_grense: true };
    case "ki_info_bekreftet":
      return { ...tilstand, ki_info_vist: true };
    case "lagret":
      return {
        ...tilstand,
        analyse_id: handling.analyse_id,
        lagret_cv_id: handling.lagret_cv_id,
        lagret_for: handling.konto,
      };
    case "lagring_glemt":
      // Den lagrede analysen finnes ikke lenger (f.eks. slettet); neste lagring blir ny.
      return { ...tilstand, analyse_id: null };
    case "nullstill":
      return STARTTILSTAND;
    default: {
      const ukjent: never = handling;
      return ukjent;
    }
  }
}

/**
 * Id-ene fra forrige lagring i økten, men bare for kontoen som lagret dem. Er en annen
 * konto innlogget nå (utlogging og ny innlogging i samme økt), gjelder de ikke, og neste
 * lagring blir en ny `POST` uten `lagret_cv_id`.
 */
export function lagringForKonto(
  tilstand: AnalyseTilstand,
  epost: string | null | undefined,
): { analyse_id: string | null; lagret_cv_id: string | null } {
  if (!epost || tilstand.lagret_for !== epost) return { analyse_id: null, lagret_cv_id: null };
  return { analyse_id: tilstand.analyse_id, lagret_cv_id: tilstand.lagret_cv_id };
}

interface AnalyseKontekstVerdi {
  tilstand: AnalyseTilstand;
  send: Dispatch<AnalyseHandling>;
}

const Kontekst = createContext<AnalyseKontekstVerdi | null>(null);

/** Holder økten for hele appen. Ligger i rot-layouten, så den overlever klientnavigasjon. */
export function AnalyseKontekst({ children }: { children: ReactNode }) {
  const [tilstand, send] = useReducer(analyseReducer, STARTTILSTAND);
  return <Kontekst.Provider value={{ tilstand, send }}>{children}</Kontekst.Provider>;
}

/** Økten og `send` for handlinger. Må brukes inne i `AnalyseKontekst`. */
export function useAnalyse(): AnalyseKontekstVerdi {
  const verdi = useContext(Kontekst);
  if (!verdi) throw new Error("useAnalyse må brukes inne i AnalyseKontekst");
  return verdi;
}
