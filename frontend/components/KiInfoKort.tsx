"use client";

import { forwardRef } from "react";

export const KI_INFO_KNAPP = "Forstått, lag forslag";
export const KI_INFO_DEMO = "Ingenting sendes i demomodus.";

/** KI-informasjonen før første generering (FR-11; EXPERIENCE.md, Voice and Tone). */
export function kiInfoTekst(modell: string): string {
  return (
    `Før vi lager noe: CV-en og stillingsannonsen din sendes til språkmodellen ${modell} fra Anthropic. ` +
    "Det skjer bare når du ber om forslag eller tekst. Vi skriver aldri inn erfaring som ikke står i CV-en."
  );
}

/**
 * Informasjonskortet før første generering i økten (DESIGN.md, state-card). Vises under
 * skrivemoduskortet; «Forstått, lag forslag» bekrefter og starter genereringen.
 * Kortet kan få fokus, slik at skjermlesere leser teksten når det dukker opp.
 */
export const KiInfoKort = forwardRef<
  HTMLElement,
  { modell: string; demomodus: boolean; vedBekreft: () => void }
>(function KiInfoKort({ modell, demomodus, vedBekreft }, ref) {
  return (
    <section
      ref={ref}
      tabIndex={-1}
      aria-labelledby="ki-info-tekst"
      className="mt-4 rounded-xl border-2 border-line-strong bg-surface px-5 py-4 text-ink"
    >
      <p id="ki-info-tekst" className="m-0">
        {kiInfoTekst(modell)}
        {demomodus && <> {KI_INFO_DEMO}</>}
      </p>
      <p className="m-0 mt-3">
        <button
          type="button"
          onClick={vedBekreft}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent"
        >
          {KI_INFO_KNAPP}
        </button>
      </p>
    </section>
  );
});
