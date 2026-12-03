"use client";

import { forwardRef } from "react";

/**
 * Enlinjes felt (e-post, passord, navn ved «Lagre») med samme utseende og regler som tekstområdet
 * (DESIGN.md, text-area; EXPERIENCE.md, Component Patterns): synlig etikett over feltet,
 * valgfri hjelpetekst, feil under feltet med ✕ og tekst koblet med `aria-describedby`.
 */
export const LinjeFelt = forwardRef<
  HTMLInputElement,
  {
    id: string;
    etikett: string;
    type: "email" | "password" | "text";
    autoComplete: string;
    verdi: string;
    vedEndring: (verdi: string) => void;
    hjelp?: string;
    feil?: string | null;
    /**
     * Feil som vises et annet sted (f.eks. «Feil e-post eller passord.» under begge feltene):
     * id-en til feilteksten. Feltet merkes ugyldig og beskrives av den, uten egen feiltekst.
     */
    feilAndreSteder?: string | null;
    skrivebeskyttet?: boolean;
    /** Største antall tegn i feltet (`maxLength`). */
    maksLengde?: number;
  }
>(function LinjeFelt(
  { id, etikett, type, autoComplete, verdi, vedEndring, hjelp, feil, feilAndreSteder, skrivebeskyttet, maksLengde },
  ref,
) {
  const hjelpId = `${id}-hjelp`;
  const feilId = `${id}-feil`;
  const beskrevet = [hjelp ? hjelpId : null, feil ? feilId : null, feilAndreSteder || null]
    .filter(Boolean)
    .join(" ");
  const ugyldig = Boolean(feil || feilAndreSteder);

  return (
    <div>
      <label htmlFor={id} className="m-0 mb-[2px] block text-item-title text-ink">
        {etikett}
      </label>
      {hjelp && (
        <p id={hjelpId} className="m-0 mb-2 text-[0.875rem] font-semibold text-ink-muted">
          {hjelp}
        </p>
      )}
      <input
        ref={ref}
        id={id}
        name={id}
        type={type}
        value={verdi}
        autoComplete={autoComplete}
        spellCheck={false}
        autoCapitalize="none"
        readOnly={skrivebeskyttet}
        maxLength={maksLengde}
        aria-invalid={ugyldig ? true : undefined}
        aria-describedby={beskrevet || undefined}
        onChange={(e) => vedEndring(e.target.value)}
        className={
          "mt-1 block min-h-knapp w-full rounded-md border-2 bg-surface px-4 py-2 font-sans text-body text-ink " +
          (ugyldig ? "border-gap" : "border-line-strong focus:border-accent")
        }
      />
      {feil && (
        <p id={feilId} className="m-0 mt-2 flex items-start gap-2 text-[0.875rem] font-extrabold text-gap">
          <span aria-hidden="true">✕</span>
          <span>{feil}</span>
        </p>
      )}
    </div>
  );
});
