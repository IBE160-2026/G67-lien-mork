"use client";

import { forwardRef, type ReactNode } from "react";

export const MAKS_ANNONSE = 15_000;

const TALL = new Intl.NumberFormat("nb-NO");

/**
 * Tekstområde (DESIGN.md, text-area; EXPERIENCE.md, Component Patterns): synlig etikett,
 * valgfri hjelpetekst, feil under feltet med ✕ og tekst koblet med `aria-describedby`,
 * og valgfri tegnteller mot `maks`.
 */
export const TekstFelt = forwardRef<
  HTMLTextAreaElement,
  {
    id: string;
    etikett: string;
    verdi: string;
    vedEndring: (verdi: string) => void;
    hjelp?: string;
    feil?: string | null;
    /** Viser «n / maks tegn» under feltet. */
    maks?: number;
    skrivebeskyttet?: boolean;
    lang?: string;
    /** Innhold mellom hjelpeteksten og tekstområdet (plass til filopplasting for CV-en). */
    children?: ReactNode;
    /** Merknad under feltet, koblet med `aria-describedby` (f.eks. etter PDF-opplasting). */
    merknad?: string | null;
  }
>(function TekstFelt(
  { id, etikett, verdi, vedEndring, hjelp, feil, maks, skrivebeskyttet, lang, children, merknad },
  ref,
) {
  const hjelpId = `${id}-hjelp`;
  const feilId = `${id}-feil`;
  const tellerId = `${id}-teller`;
  const merknadId = `${id}-merknad`;
  const beskrevet = [
    hjelp ? hjelpId : null,
    merknad ? merknadId : null,
    feil ? feilId : null,
    maks ? tellerId : null,
  ]
    .filter(Boolean)
    .join(" ");
  // Tegn som kodepunkter, slik tjeneren teller dem.
  const antall = maks ? Array.from(verdi).length : 0;
  // Bare et varsel; tjeneren avgjør grensen (ANNONSE_FOR_LANG).
  const forLang = maks !== undefined && antall > maks;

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
      {children}
      <textarea
        ref={ref}
        id={id}
        value={verdi}
        lang={lang}
        readOnly={skrivebeskyttet}
        aria-invalid={feil ? true : undefined}
        aria-describedby={beskrevet || undefined}
        onChange={(e) => vedEndring(e.target.value)}
        className={
          "mt-1 block min-h-[240px] w-full resize-y rounded-md border-2 bg-surface p-4 font-sans text-body text-ink placeholder:text-ink-muted " +
          // Med feil beholdes feilkanten også i fokus; fokusringen viser fokus (mockup: «bad focus»).
          (feil ? "border-gap" : "border-line-strong focus:border-accent")
        }
      />
      {merknad && (
        <p id={merknadId} className="m-0 mt-1 text-note text-ink-muted">
          {merknad}
        </p>
      )}
      {feil && (
        <p id={feilId} className="m-0 mt-2 flex items-start gap-2 text-[0.875rem] font-extrabold text-gap">
          <span aria-hidden="true">✕</span>
          <span>{feil}</span>
        </p>
      )}
      {maks && (
        <p
          id={tellerId}
          className={"m-0 mt-2 text-right text-note " + (forLang ? "font-extrabold text-gap" : "text-ink-muted")}
        >
          {forLang && (
            <>
              <span aria-hidden="true">✕</span> For lang:{" "}
            </>
          )}
          {TALL.format(antall)} / {TALL.format(maks)} tegn
        </p>
      )}
    </div>
  );
});
