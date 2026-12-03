"use client";

import type { Ref } from "react";
import type { Skrivemodus } from "@/lib/api";
import { FeilKort } from "./FeilKort";

interface Valg {
  verdi: Skrivemodus;
  navn: string;
  kort: string;
  beskrivelse: string;
}

export const SKRIVEMODUSER: readonly Valg[] = [
  {
    verdi: "foresla",
    navn: "Foreslå",
    kort: "du får råd og skriver selv",
    beskrivelse: "Du får råd om hva du kan endre i CV-en, med sitat fra CV-en.",
  },
  {
    verdi: "skriv_om",
    navn: "Skriv om",
    kort: "du får tekst du kan bruke",
    beskrivelse: "Du får omskrevne tekster ved siden av originalen, og et utkast til søknadsbrev.",
  },
];

export const LAG_FORSLAG = "Lag forslag";

/**
 * Skrivemoduskortet på Forbedre (EXPERIENCE.md, Skrivemodusvalg; key-forbedre-mockupen):
 * radiogruppe i `fieldset`/`legend` med Foreslå forhåndsvalgt, hjelpeteksten og
 * primærknappen «Lag forslag». Under kjøring viser knappen «Lager forslag…», og før
 * modusen er kjent «Laster …»; da er den `aria-disabled` og gjør ingenting. Når tjeneren
 * har svart `GRENSE_TRINN2` (`grense`), står meldingen over knappen, og knappen er
 * `aria-disabled` (blir i tabulatorrekkefølgen), gjør ingenting og er beskrevet av
 * meldingen (NFR-12; EXPERIENCE.md, Voice and Tone). Meldingen får fokus i stedet for
 * `role="alert"`, så den leses opp én gang.
 */
export function SkrivemodusVelger({
  valgt,
  vedValg,
  vedLagForslag,
  kjorer,
  laster = false,
  grense = null,
  grenseRef,
}: {
  valgt: Skrivemodus;
  vedValg: (modus: Skrivemodus) => void;
  vedLagForslag: () => void;
  kjorer: boolean;
  /** Modusen er ikke kjent ennå (`GET /api/status`); knappen venter. */
  laster?: boolean;
  /** Meldingen for `GRENSE_TRINN2` fra API-et; da er «Lag forslag» avslått. */
  grense?: string | null;
  grenseRef?: Ref<HTMLDivElement>;
}) {
  const opptatt = kjorer || laster || grense !== null;
  const grenseId = "skrivemodus-grense";
  return (
    <section
      aria-labelledby="skrivemodus-tittel"
      className="mt-5 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6"
    >
      <fieldset className="m-0 min-w-0 border-0 p-0">
        <legend id="skrivemodus-tittel" className="mb-3 p-0 text-group-title text-ink">
          Skrivemodus
        </legend>
        <div className="grid grid-cols-1 gap-3 @bred:grid-cols-2">
          {SKRIVEMODUSER.map((valg) => {
            const notatId = `skrivemodus-${valg.verdi}-notat`;
            return (
              <label
                key={valg.verdi}
                className="flex min-h-tap cursor-pointer items-start gap-3 rounded-md border-2 border-line-strong bg-canvas px-[14px] py-3 has-checked:border-accent has-checked:bg-surface has-checked:outline-2 has-checked:-outline-offset-2 has-checked:outline-accent"
              >
                <input
                  type="radio"
                  name="skrivemodus"
                  value={valg.verdi}
                  checked={valgt === valg.verdi}
                  aria-describedby={notatId}
                  onChange={() => vedValg(valg.verdi)}
                  className="mt-[2px] size-[22px] shrink-0 accent-accent"
                />
                <span className="min-w-0">
                  <span className="block text-item-title text-ink">
                    {valg.navn}: <span className="font-semibold">{valg.kort}</span>
                  </span>
                  <span id={notatId} className="block text-quote font-semibold text-ink-muted">
                    {valg.beskrivelse}
                  </span>
                </span>
              </label>
            );
          })}
        </div>
        {grense && (
          <div ref={grenseRef} tabIndex={-1} className="mt-[14px]">
            <FeilKort id={grenseId} melding={grense} varsle={false} />
          </div>
        )}
        <div className="mt-[14px] flex flex-wrap items-center justify-between gap-3">
          <p className="m-0 text-note text-ink-muted">Du kan bytte før hver generering.</p>
          <button
            type="button"
            aria-disabled={opptatt || undefined}
            aria-describedby={grense ? grenseId : undefined}
            onClick={() => {
              if (!opptatt) vedLagForslag();
            }}
            className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
          >
            {kjorer ? "Lager forslag…" : laster ? "Laster …" : LAG_FORSLAG}
          </button>
        </div>
      </fieldset>
    </section>
  );
}
