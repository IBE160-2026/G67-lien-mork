"use client";

import { useEffect, useId, useRef, useState } from "react";
import { TemaVelger } from "./TemaVelger";

/**
 * «Meny» i toppfeltet (EXPERIENCE.md, Meny-panel): panel under toppfeltet med
 * gruppen «Utseende». Enter/Mellomrom åpner og lukker (vanlig knapp), Esc lukker og
 * gir fokus tilbake til knappen, klikk utenfor og fokus ut av menyen lukker.
 * Fanger ikke fokus.
 * Flere punkter («Slik regnes scoren», «Logg inn») kommer i senere stories.
 */
export function Meny() {
  const [apen, setApen] = useState(false);
  const panelId = useId();
  const knapp = useRef<HTMLButtonElement>(null);
  const omrade = useRef<HTMLDivElement>(null);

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
        onClick={() => setApen((forrige) => !forrige)}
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
        <TemaVelger />
      </div>
    </div>
  );
}
