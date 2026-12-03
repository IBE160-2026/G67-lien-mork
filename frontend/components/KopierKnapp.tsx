"use client";

import { useEffect, useRef, useState } from "react";

export const KOPIERT_VARIGHET_MS = 2000;

/**
 * «Kopier»-knapp (FR-16; EXPERIENCE.md, Interaction Primitives: Kopiering): skriver ren
 * tekst til utklippstavlen. Etiketten blir «Kopiert» i 2 sekunder, og det meldes i et
 * `aria-live`-område; et nytt klikk innen 2 sekunder meldes på nytt. Feiler
 * utklippstavlen, skjer ingenting synlig og ingenting krasjer.
 */
export function KopierKnapp({
  etikett,
  tekst,
  navn,
}: {
  etikett: string;
  tekst: () => string;
  /** Tilgjengelig navn med kontekst (`aria-label`) når den synlige etiketten er kort. */
  navn?: string;
}) {
  const [kopiert, setKopiert] = useState(false);
  const [melding, setMelding] = useState("");
  const tidtakere = useRef<ReturnType<typeof setTimeout>[]>([]);
  const montert = useRef(true);

  useEffect(() => {
    montert.current = true;
    return () => {
      montert.current = false;
      tidtakere.current.forEach(clearTimeout);
      tidtakere.current = [];
    };
  }, []);

  async function kopier() {
    const verdi = tekst();
    // Ingenting å kopiere: ingen skriving og ingen «Kopiert».
    if (verdi.trim() === "") return;
    try {
      await navigator.clipboard.writeText(verdi);
    } catch {
      return;
    }
    if (!montert.current) return;
    tidtakere.current.forEach(clearTimeout);
    setKopiert(true);
    // Tøm først, så settes teksten igjen: da meldes «Kopiert» også ved klikk nummer to.
    setMelding("");
    tidtakere.current = [
      setTimeout(() => {
        if (montert.current) setMelding("Kopiert");
      }, 50),
      setTimeout(() => {
        if (!montert.current) return;
        setKopiert(false);
        setMelding("");
      }, KOPIERT_VARIGHET_MS),
    ];
  }

  return (
    <>
      <button
        type="button"
        onClick={kopier}
        aria-label={navn && !kopiert ? navn : undefined}
        className="inline-flex min-h-knapp shrink-0 cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button whitespace-nowrap text-accent"
      >
        {kopiert ? "Kopiert" : etikett}
      </button>
      <span role="status" aria-live="polite" className="sr-only">
        {melding}
      </span>
    </>
  );
}
