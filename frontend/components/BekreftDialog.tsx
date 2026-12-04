"use client";

import { useEffect, useRef, type KeyboardEvent } from "react";

const FOKUSERBAR =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export const AVBRYT_ETIKETT = "Avbryt";

/**
 * Bekreftelsesdialog for sletting (EXPERIENCE.md, Component Patterns: Bekreftelsesdialog;
 * FR-23). Modal, ett nivå dyp: `<dialog>` med `showModal()`, så resten av siden er
 * utilgjengelig mens den er åpen. Fokus går til «Avbryt» ved åpning, Tab og Shift+Tab går i
 * ring inne i dialogen, og Esc lukker som «Avbryt». Utløseren gir fokus tilbake når dialogen
 * er fjernet (det gjør siden, se `LagreKnapp`). Kortstil over en halvtransparent skrim, uten
 * skygge (DESIGN.md, Elevation & Depth).
 *
 * Mens slettingen går (`opptatt`), er knappene avslått (`aria-disabled`) og Esc gjør
 * ingenting, så svaret alltid kommer fram. En feil vises over knappene.
 */
export function BekreftDialog({
  id,
  tekst,
  bekreftEtikett,
  opptattEtikett,
  opptatt,
  feil,
  vedBekreft,
  vedAvbryt,
}: {
  /** Unik id for dialogen; brukes til `aria-labelledby`. */
  id: string;
  tekst: string;
  bekreftEtikett: string;
  opptattEtikett: string;
  opptatt: boolean;
  /** Feilmeldingen fra siste forsøk, eller null. */
  feil: string | null;
  vedBekreft: () => void;
  vedAvbryt: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const avbryt = useRef<HTMLButtonElement>(null);
  const tekstId = `${id}-tekst`;

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (!element.open) element.showModal();
    avbryt.current?.focus();
    return () => {
      if (element.open) element.close();
    };
  }, []);

  useEffect(() => {
    const element = dialog.current;
    const vedEsc = (e: Event) => {
      // Nettleseren ville lukket selv; React styrer i stedet om dialogen vises.
      e.preventDefault();
      if (!opptatt) vedAvbryt();
    };
    // Lukker nettleseren likevel (Esc som ikke kan avbrytes), følger React etter. Er dialogen
    // åpnet igjen i mellomtiden (React kjører effekter to ganger i utvikling), gjelder den
    // ikke lenger. Mens slettingen går, kan dialogen ikke lukkes: den åpnes igjen.
    const vedLukking = () => {
      if (!element || element.open) return;
      if (opptatt) element.showModal();
      else vedAvbryt();
    };
    element?.addEventListener("cancel", vedEsc);
    element?.addEventListener("close", vedLukking);
    return () => {
      element?.removeEventListener("cancel", vedEsc);
      element?.removeEventListener("close", vedLukking);
    };
  }, [opptatt, vedAvbryt]);

  function fangFokus(e: KeyboardEvent<HTMLDialogElement>) {
    if (e.key !== "Tab" || !dialog.current) return;
    const fokuserbare = [...dialog.current.querySelectorAll<HTMLElement>(FOKUSERBAR)];
    if (fokuserbare.length === 0) return;
    const forste = fokuserbare[0];
    const siste = fokuserbare[fokuserbare.length - 1];
    if (e.shiftKey && document.activeElement === forste) {
      e.preventDefault();
      siste.focus();
    } else if (!e.shiftKey && document.activeElement === siste) {
      e.preventDefault();
      forste.focus();
    }
  }

  return (
    <dialog
      ref={dialog}
      role="alertdialog"
      aria-modal="true"
      aria-labelledby={tekstId}
      onKeyDown={fangFokus}
      className="dialog-skrim fixed inset-0 m-auto h-fit w-[calc(100%-2rem)] max-w-[28rem] rounded-xl border-2 border-line-strong bg-surface p-5 text-ink @bred:rounded-card @bred:p-6"
    >
      <p id={tekstId} className="m-0 text-lead text-ink [overflow-wrap:anywhere]">
        {tekst}
      </p>
      {feil && (
        <p role="alert" className="m-0 mt-4 flex items-start gap-2 text-ink">
          <span aria-hidden="true" className="font-black text-gap">
            ✕
          </span>
          <span>{feil}</span>
        </p>
      )}
      <div className="mt-5 flex flex-wrap gap-3">
        <button
          type="button"
          aria-disabled={opptatt || undefined}
          onClick={() => {
            if (!opptatt) vedBekreft();
          }}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
        >
          {opptatt ? opptattEtikett : bekreftEtikett}
        </button>
        <button
          ref={avbryt}
          type="button"
          aria-disabled={opptatt || undefined}
          onClick={() => {
            if (!opptatt) vedAvbryt();
          }}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent aria-disabled:cursor-default"
        >
          {AVBRYT_ETIKETT}
        </button>
      </div>
    </dialog>
  );
}
