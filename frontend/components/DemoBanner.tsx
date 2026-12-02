"use client";

import { useEffect, useState } from "react";
import { hentStatus } from "@/lib/status";

export const DEMOBANNER_TEKST = "Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.";

/**
 * Demobanneret (DESIGN.md, demo-banner): over toppfeltet på alle skjermer når
 * `/api/status` sier `demomodus: true`. Kan ikke lukkes. Feiler kallet, vises ingenting.
 */
export function DemoBanner() {
  const [demomodus, setDemomodus] = useState(false);

  useEffect(() => {
    const avbryt = new AbortController();
    hentStatus(avbryt.signal).then((status) => {
      if (!avbryt.signal.aborted) setDemomodus(status?.demomodus === true);
    });
    return () => avbryt.abort();
  }, []);

  if (!demomodus) return null;

  return (
    <div
      role="status"
      className="mx-4 mt-4 flex items-center gap-3 rounded-md border-2 border-partial bg-partial-bg px-5 py-3 text-note text-partial @bred:mx-side-pad"
    >
      <span aria-hidden="true" className="font-black">
        ⚠
      </span>
      <span>{DEMOBANNER_TEKST}</span>
    </div>
  );
}
