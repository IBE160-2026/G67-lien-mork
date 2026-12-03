"use client";

import { useEffect, useRef, type FormEvent, type KeyboardEvent } from "react";
import { LinjeFelt } from "@/components/LinjeFelt";
import { meldingFor, type Feil } from "@/lib/meldinger";

export const NAVN_ETIKETT = "Navn på analysen";
export const DIALOG_TITTEL = "Lagre analysen";

/** Lengste navn tjeneren godtar (`MAKS_NAVN` i `services/historikk.py`). */
export const MAKS_NAVN = 120;

const FOKUSERBAR =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Navn ved lagring (EXPERIENCE.md, Component Patterns: Navn-ved-lagring; FR-19): en liten
 * modal dialog med «Navn på analysen» og «Lagre»/«Avbryt». Bruker `<dialog>` med
 * `showModal()`, så resten av siden er utilgjengelig mens den er åpen; Tab og Shift+Tab går
 * i ring inne i dialogen, og Esc lukker som «Avbryt». Utløseren gir fokus tilbake når
 * dialogen lukkes. Kortstil over en halvtransparent skrim, uten skygge (DESIGN.md,
 * Elevation & Depth).
 *
 * Mens lagringen går, er knappene avslått (`aria-disabled`) og Esc gjør ingenting, så
 * resultatet av kallet alltid kommer fram. En feil med felt `navn` vises under feltet;
 * andre feil vises over knappene.
 */
export function LagreDialog({
  navn,
  vedEndring,
  feil,
  lagrer,
  vedLagre,
  vedAvbryt,
}: {
  navn: string;
  vedEndring: (navn: string) => void;
  feil: Feil | null;
  lagrer: boolean;
  vedLagre: () => void;
  vedAvbryt: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const felt = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (!element.open) element.showModal();
    felt.current?.focus();
    felt.current?.select();
    return () => {
      if (element.open) element.close();
    };
  }, []);

  useEffect(() => {
    // En ny feil for navnet: fokus tilbake til feltet.
    if (feil?.felt === "navn") felt.current?.focus();
  }, [feil]);

  useEffect(() => {
    const element = dialog.current;
    const vedEsc = (e: Event) => {
      // Nettleseren ville lukket selv; React styrer i stedet om dialogen vises.
      e.preventDefault();
      if (!lagrer) vedAvbryt();
    };
    // Lukker nettleseren likevel (Esc som ikke kan avbrytes), følger React etter. Hendelsen
    // kommer etter lukkingen; er dialogen åpnet igjen i mellomtiden (React kjører effekter
    // to ganger i utvikling), gjelder den ikke lenger.
    // Mens lagringen går, kan dialogen ikke lukkes: den åpnes igjen.
    const vedLukking = () => {
      if (!element || element.open) return;
      if (lagrer) element.showModal();
      else vedAvbryt();
    };
    element?.addEventListener("cancel", vedEsc);
    element?.addEventListener("close", vedLukking);
    return () => {
      element?.removeEventListener("cancel", vedEsc);
      element?.removeEventListener("close", vedLukking);
    };
  }, [lagrer, vedAvbryt]);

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

  function vedInnsending(e: FormEvent) {
    e.preventDefault();
    if (!lagrer) vedLagre();
  }

  const navnFeil = feil?.felt === "navn" ? meldingFor(feil) : null;
  const annenFeil = feil && feil.felt !== "navn" ? meldingFor(feil) : null;

  return (
    <dialog
      ref={dialog}
      aria-labelledby="lagre-tittel"
      onKeyDown={fangFokus}
      className="dialog-skrim fixed inset-0 m-auto h-fit w-[calc(100%-2rem)] max-w-[28rem] rounded-xl border-2 border-line-strong bg-surface p-5 text-ink @bred:rounded-card @bred:p-6"
    >
      <form noValidate onSubmit={vedInnsending}>
        <h2 id="lagre-tittel" className="m-0 mb-4 text-group-title text-ink">
          {DIALOG_TITTEL}
        </h2>
        <LinjeFelt
          ref={felt}
          id="analyse-navn"
          etikett={NAVN_ETIKETT}
          type="text"
          autoComplete="off"
          verdi={navn}
          vedEndring={vedEndring}
          feil={navnFeil}
          skrivebeskyttet={lagrer}
          maksLengde={MAKS_NAVN}
        />
        {annenFeil && (
          <p role="alert" className="m-0 mt-4 flex items-start gap-2 text-ink">
            <span aria-hidden="true" className="font-black text-gap">
              ✕
            </span>
            <span>{annenFeil}</span>
          </p>
        )}
        <div className="mt-5 flex flex-wrap gap-3">
          <button
            type="submit"
            aria-disabled={lagrer || undefined}
            className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
          >
            {lagrer ? "Lagrer…" : "Lagre"}
          </button>
          <button
            type="button"
            aria-disabled={lagrer || undefined}
            onClick={() => {
              if (!lagrer) vedAvbryt();
            }}
            className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent aria-disabled:cursor-default"
          >
            Avbryt
          </button>
        </div>
      </form>
    </dialog>
  );
}
