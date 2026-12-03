"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { useKonto, useLoggUt } from "@/lib/KontoKontekst";
import { loggInnSti, naavaerendeSti, vanligKlikk } from "@/lib/konto";
import { meldingFor } from "@/lib/meldinger";
import { LOGG_INN_STI, REGISTRER_STI, SCOREREGEL_STI } from "@/lib/stier";
import { TemaVelger } from "./TemaVelger";

/**
 * «Meny» i toppfeltet (EXPERIENCE.md, Meny-panel): panel under toppfeltet med
 * lenken «Slik regnes scoren» øverst, gruppen «Utseende» og «Logg inn» (utlogget) eller
 * «Logg ut» (innlogget, FR-18) nederst. Enter/Mellomrom åpner
 * og lukker (vanlig knapp), Esc lukker og gir fokus tilbake til knappen, klikk
 * utenfor og fokus ut av menyen lukker. Fanger ikke fokus. Lenkene lukker panelet.
 */
const MENYLENKE =
  "-mx-2 flex min-h-tap items-center rounded-sm px-2 font-extrabold text-accent no-underline hover:underline focus-visible:underline aria-[current=page]:bg-canvas aria-[current=page]:text-ink aria-[current=page]:no-underline";

export function Meny() {
  const [apen, setApen] = useState(false);
  const panelId = useId();
  const knapp = useRef<HTMLButtonElement>(null);
  const omrade = useRef<HTMLDivElement>(null);
  const sti = usePathname();
  const paKonto = sti === LOGG_INN_STI || sti === REGISTRER_STI;
  const router = useRouter();
  const { konto, lastet } = useKonto();
  const { loggUtNa, loggerUt, feil: utFeil, nullstillFeil } = useLoggUt();

  /**
   * Logg ut: kallet sletter cookien, så navigeres det på klienten til Analyse (ingen full
   * sideinnlasting, så økten i `AnalyseKontekst` beholdes, AD-9). Fokus går til «Meny».
   */
  async function vedLoggUt() {
    if (!(await loggUtNa())) return;
    setApen(false);
    knapp.current?.focus();
    if (sti !== "/") router.push("/");
  }

  useEffect(() => {
    if (!apen) return;

    const vedTast = (hendelse: KeyboardEvent) => {
      if (hendelse.key === "Escape") {
        setApen(false);
        knapp.current?.focus();
      }
    };
    const vedTrykk = (hendelse: PointerEvent) => {
      if (!omrade.current?.contains(hendelse.target as Node)) setApen(false);
    };

    document.addEventListener("keydown", vedTast);
    document.addEventListener("pointerdown", vedTrykk);
    return () => {
      document.removeEventListener("keydown", vedTast);
      document.removeEventListener("pointerdown", vedTrykk);
    };
  }, [apen]);

  return (
    <div
      ref={omrade}
      onBlur={(hendelse) => {
        // Fokus som går ut av menyen (f.eks. Tab forbi siste valg) lukker panelet.
        if (!omrade.current?.contains(hendelse.relatedTarget as Node | null)) setApen(false);
      }}
    >
      <button
        ref={knapp}
        type="button"
        aria-expanded={apen}
        aria-controls={panelId}
        onClick={() => {
          // Feilen fra et tidligere forsøk på å logge ut vises ikke når menyen åpnes igjen.
          if (!apen) nullstillFeil();
          setApen((forrige) => !forrige);
        }}
        className="inline-flex min-h-tap cursor-pointer items-center rounded-full border-2 border-line-strong bg-surface px-[14px] text-button text-accent aria-expanded:border-accent"
      >
        Meny
      </button>
      <div
        id={panelId}
        role="group"
        aria-label="Meny"
        hidden={!apen}
        // Klikk på flater i panelet som ikke kan få fokus, gir fokus til panelet, slik
        // at fokus fortsatt er inne i menyen og panelet holdes åpent.
        tabIndex={-1}
        className="absolute top-[calc(100%-4px)] right-4 z-10 outline-none @bred:right-side-pad w-[min(300px,calc(100%-24px))] rounded-lg border-2 border-line-strong bg-surface px-5 py-4 text-ink"
      >
        <Link
          href={SCOREREGEL_STI}
          aria-current={sti === SCOREREGEL_STI ? "page" : undefined}
          onClick={() => {
            setApen(false);
            // Allerede på siden: ingen sidebytte flytter fokus, så det går tilbake til «Meny».
            if (sti === SCOREREGEL_STI) knapp.current?.focus();
          }}
          className={MENYLENKE + " mb-2"}
        >
          Slik regnes scoren
        </Link>
        <TemaVelger />
        <div className="mt-2 border-t-2 border-line pt-2">
          {/* Før vi vet hvem som er innlogget, vises verken «Logg inn» eller «Logg ut». */}
          {lastet && konto && (
            <>
              <button
                type="button"
                aria-disabled={loggerUt || undefined}
                onClick={() => void vedLoggUt()}
                className={MENYLENKE + " w-[calc(100%+1rem)] cursor-pointer border-0 bg-transparent text-left text-base"}
              >
                Logg ut
              </button>
              {utFeil && (
                <p role="alert" className="m-0 mt-1 flex items-start gap-2 text-[0.875rem] font-extrabold text-gap">
                  <span aria-hidden="true">✕</span>
                  <span>{meldingFor(utFeil)}</span>
                </p>
              )}
            </>
          )}
          {lastet && !konto && (
            <Link
              href={loggInnSti(sti)}
              aria-current={paKonto ? "page" : undefined}
              onClick={(e) => {
                setApen(false);
                // Allerede på siden: ingen sidebytte flytter fokus, så det går tilbake til «Meny».
                if (sti === LOGG_INN_STI) {
                  knapp.current?.focus();
                } else if (vanligKlikk(e)) {
                  // Målet tar med søk og anker, som `href` (tegnet på tjeneren) ikke kjenner.
                  e.preventDefault();
                  router.push(loggInnSti(naavaerendeSti()));
                }
              }}
              className={MENYLENKE}
            >
              Logg inn
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
