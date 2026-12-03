"use client";

import { useEffect, useRef, useState, type DragEvent } from "react";
import { postPdf } from "@/lib/api";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { visStorrelse } from "@/lib/storrelse";
import { FeilKort } from "./FeilKort";

/** Filen som er lest ut: bare navn og størrelse vises; innholdet ligger i CV-feltet. */
export interface LestFil {
  navn: string;
  storrelse: number;
}

const SEKUNDAER_KNAPP =
  "inline-flex min-h-tap shrink-0 cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[18px] text-button text-accent aria-disabled:cursor-default";

/**
 * Filopplasting for CV-en (DESIGN.md, file-drop; EXPERIENCE.md, Component Patterns og
 * mockups/key-analyse-inndata.html). «Last opp PDF» åpner filvelgeren (en vanlig knapp,
 * så Enter og Mellomrom virker), og en PDF kan dras inn i feltet. Utlest tekst går til
 * CV-feltet med `vedLest`; deretter vises filnavn og størrelse med «Fjern».
 *
 * Feil: `PDF_UTEN_TEKST` gir et feilkort med «Lim inn som tekst», som flytter fokus til
 * CV-feltet; andre feil (f.eks. `PDF_UGYLDIG`) vises under filfeltet. Teksten studenten
 * allerede har i CV-feltet, endres aldri ved feil.
 */
export function FilSlipp({
  id,
  feltId,
  fil,
  cv,
  laast = false,
  vedLest,
  vedFjern,
  vedLeser,
}: {
  /** Prefiks for id-ene i komponenten. */
  id: string;
  /** Id-en til CV-feltet («Lim inn som tekst» flytter fokus dit). */
  feltId: string;
  /** Filen som er lest ut, eller null. */
  fil: LestFil | null;
  /** Teksten i CV-feltet nå; en PDF-feil skjules når studenten endrer den. */
  cv: string;
  /** Når en analyse kjører, kan det ikke lastes opp. */
  laast?: boolean;
  vedLest: (fil: LestFil, cv: string) => void;
  vedFjern: () => void;
  /** Sier fra når en PDF leses og når den er ferdig (skjemaet låser CV-feltet og «Analyser» imens). */
  vedLeser?: (leser: boolean) => void;
}) {
  // Feilen huskes sammen med CV-teksten den kom ved; endres teksten, vises den ikke lenger.
  const [feilVed, setFeilVed] = useState<{ feil: Feil; cv: string } | null>(null);
  const feil = feilVed && feilVed.cv === cv ? feilVed.feil : null;
  const [leser, setLeserTilstand] = useState(false);
  const [melding, setMelding] = useState("");
  const [aktiv, setAktiv] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const velgKnapp = useRef<HTMLButtonElement>(null);
  const avbryt = useRef<AbortController | null>(null);
  const flyttFokus = useRef(false);
  const fjernKnapp = useRef<HTMLButtonElement>(null);
  const fokusFjern = useRef(false);
  const feilId = `${id}-feil`;
  const opptatt = leser || laast;

  useEffect(() => () => avbryt.current?.abort(), []);

  // En fil som slippes like utenfor feltet skal ikke åpne PDF-en i nettleseren.
  useEffect(() => {
    const stopp = (e: globalThis.DragEvent) => {
      if (e.dataTransfer?.types.includes("Files")) e.preventDefault();
    };
    window.addEventListener("dragover", stopp);
    window.addEventListener("drop", stopp);
    return () => {
      window.removeEventListener("dragover", stopp);
      window.removeEventListener("drop", stopp);
    };
  }, []);

  // Etter «Fjern» kommer filfeltet tilbake; fokus går til «Last opp PDF».
  useEffect(() => {
    if (fil === null && flyttFokus.current) {
      flyttFokus.current = false;
      velgKnapp.current?.focus();
    }
    // Etter en vellykket opplasting går fokus til «Fjern» (ikke til <body>).
    if (fil !== null && fokusFjern.current) {
      fokusFjern.current = false;
      fjernKnapp.current?.focus();
    }
  }, [fil]);

  function setLeser(verdi: boolean) {
    setLeserTilstand(verdi);
    vedLeser?.(verdi);
  }

  async function lastOpp(valgt: File) {
    if (opptatt) return;
    avbryt.current?.abort();
    const kontroller = new AbortController();
    avbryt.current = kontroller;
    setFeilVed(null);
    setMelding("Leser PDF-en.");
    setLeser(true);
    const svar = await postPdf(valgt, kontroller.signal);
    if (kontroller.signal.aborted) return;
    setLeser(false);
    if (svar.ok) {
      fokusFjern.current = true;
      setMelding("CV-en er fylt inn fra PDF-en.");
      vedLest({ navn: valgt.name, storrelse: valgt.size }, svar.data.cv);
    } else {
      setMelding("");
      setFeilVed({ feil: svar.feil[0], cv });
    }
  }

  function vedSlipp(e: DragEvent) {
    e.preventDefault();
    setAktiv(false);
    if (opptatt) return;
    const filer = e.dataTransfer.files;
    if (filer.length > 1) {
      setMelding("");
      setFeilVed({ feil: { kode: "PDF_UGYLDIG", felt: "pdf", detaljer: null }, cv });
      return;
    }
    if (filer[0]) void lastOpp(filer[0]);
  }

  function vedDraOver(e: DragEvent) {
    e.preventDefault();
    e.dataTransfer.dropEffect = opptatt ? "none" : "copy";
    if (!opptatt) setAktiv(true);
  }

  function vedDraUt(e: DragEvent) {
    // Bare når pekeren forlater hele feltet, ikke når den går over et barn.
    if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setAktiv(false);
  }

  const status = (
    <span role="status" aria-live="polite" className="sr-only">
      {melding}
    </span>
  );

  if (fil) {
    return (
      <>
        {status}
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-md border-2 border-line-strong bg-canvas px-[14px] py-3">
          <span className="min-w-0 [overflow-wrap:anywhere]">
            <b className="font-black">{fil.navn}</b> · {visStorrelse(fil.storrelse)}
          </span>
          <button
            ref={fjernKnapp}
            type="button"
            aria-label={`Fjern ${fil.navn}`}
            onClick={() => {
              flyttFokus.current = true;
              vedFjern();
            }}
            className={SEKUNDAER_KNAPP}
          >
            Fjern
          </button>
        </div>
      </>
    );
  }

  const utenTekst = feil?.kode === "PDF_UTEN_TEKST";

  // Statusområdet står først i begge grenene, så det beholdes (og leses opp) når filraden kommer.
  return (
    <>
      {status}
      <div
        onDragOver={vedDraOver}
        onDragEnter={vedDraOver}
        onDragLeave={vedDraUt}
        onDrop={vedSlipp}
        data-testid="fil-slipp"
        data-aktiv={aktiv || undefined}
        className={
          "mb-4 flex min-h-[96px] flex-wrap items-center gap-[14px] rounded-md border-2 border-dashed bg-canvas p-6 " +
          (aktiv ? "border-accent" : "border-line-strong")
        }
      >
        <span aria-hidden="true" className="text-[1.625rem] leading-none">
          ⇪
        </span>
        <span className="min-w-0 flex-1 basis-48">
          <b className="block font-black">Dra filen hit, eller velg den.</b>
          <span id={`${id}-hjelp`} className="block text-note text-ink-muted">
            Bare PDF, under 5 MB.
          </span>
        </span>
        <button
          ref={velgKnapp}
          type="button"
          aria-disabled={opptatt || undefined}
          aria-describedby={[`${id}-hjelp`, feil && !utenTekst ? feilId : null].filter(Boolean).join(" ")}
          onClick={() => {
            if (!opptatt) input.current?.click();
          }}
          className={SEKUNDAER_KNAPP}
        >
          {leser ? "Leser PDF-en…" : "Last opp PDF"}
        </button>
        <input
          ref={input}
          type="file"
          accept="application/pdf"
          tabIndex={-1}
          aria-hidden="true"
          className="hidden"
          onChange={(e) => {
            const valgt = e.target.files?.[0];
            // Tømmes, så samme fil kan velges på nytt etter en feil.
            e.target.value = "";
            if (valgt) void lastOpp(valgt);
          }}
        />
      </div>
      {feil && utenTekst && (
        <div className="mb-4">
          <FeilKort
            id={feilId}
            melding={meldingFor(feil)}
            handling="Lim inn som tekst"
            vedHandling={() => document.getElementById(feltId)?.focus()}
          />
        </div>
      )}
      {feil && !utenTekst && (
        <p
          id={feilId}
          role="alert"
          className="m-0 -mt-2 mb-4 flex items-start gap-2 text-[0.875rem] font-extrabold text-gap"
        >
          <span aria-hidden="true">✕</span>
          <span>{meldingFor(feil)}</span>
        </p>
      )}
    </>
  );
}
