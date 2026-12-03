"use client";

import { useEffect, useRef, useState, type FormEvent, type MouseEvent, type ReactNode } from "react";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import type { AnalyseForesporsel } from "@/lib/api";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { useAnalyseKjoring } from "@/lib/useAnalyseKjoring";
import { FeilKort } from "./FeilKort";
import { FremdriftKort } from "./FremdriftKort";
import { TekstFelt } from "./TekstFelt";

export type Skjemafelt = "cv" | "annonse";

/** Ett tekstfelt i skjemaet, i den rekkefølgen det vises. */
export interface FeltOppsett {
  navn: Skjemafelt;
  etikett: string;
  hjelp: string;
  /** Viser tegnteller mot `maks` (bare visning; tjeneren avgjør grensen). */
  maks?: number;
  lang?: string;
  /**
   * Innhold mellom hjelpeteksten og tekstområdet (f.eks. filopplasting for CV-en). Som
   * funksjon får det `settVerdi`, som endrer feltet som om studenten skrev (ikke mens en
   * analyse kjører), `laast` (en analyse kjører) og `settVenter`: mens den er satt (f.eks.
   * en PDF leses), er feltet skrivebeskyttet og «Analyser» venter.
   */
  foran?:
    | ReactNode
    | ((felt: {
        settVerdi: (verdi: string) => void;
        laast: boolean;
        settVenter: (venter: boolean) => void;
      }) => ReactNode);
  /** Merknad under tekstområdet (f.eks. «Dette leste vi ut av PDF-en …»). */
  merknad?: string | null;
}

const TOM: Record<Skjemafelt, string> = {
  cv: meldingFor({ kode: "TOM_TEKST", felt: "cv" }),
  annonse: meldingFor({ kode: "TOM_TEKST", felt: "annonse" }),
};

/** Feil som hører til et felt og vises under det; alle andre vises i feilkortet. */
const FELTKODER: readonly Feil["kode"][] = [
  "TOM_TEKST",
  "ANNONSE_FOR_LANG",
  "SPRAK_FOR_KORT",
  "SPRAK_IKKE_STOTTET",
  "INGEN_NOKKELORD",
];

const gjelderFelt = (f: Feil, navn: Skjemafelt) => f.felt === navn && FELTKODER.includes(f.kode);
const erFeltfeil = (f: Feil) => gjelderFelt(f, "cv") || gjelderFelt(f, "annonse");

/**
 * Felles inndataskjema for Analyse (normal modus) og «Endre CV og analyser på nytt»
 * (EXPERIENCE.md, Component Patterns: text-area, button-primary; State Patterns: Feil i
 * skjema, Feil med mulighet for nytt forsøk, Lasting med fremdrift).
 *
 * Feltverdiene står bare i økten (`AnalyseKontekst`) og endres med `cv_endret` og
 * `annonse_endret`. Tomme felt (også bare mellomrom) sendes aldri: feilen vises under
 * feltet, en oppsummering øverst når det er mer enn én feil, og fokus går til første
 * felt med feil. Feil fra API-et med `felt` vises under feltet; andre i feilkortet med
 * «Prøv igjen» (i demomodus gir `BARE_TESTPAR` en lenke til testparene). `GRENSE_TIME`
 * vises over knappen, og «Analyser» er avslått (`disabled`, beskrevet av meldingen) til et
 * felt endres; da sendes ingen forespørsel (NFR-12). Tekstene
 * beholdes alltid. Ingen andre sjekker gjøres her; lengde og språk avgjør tjeneren.
 */
export function InndataSkjema({
  prefiks,
  felter,
  lagForesporsel,
  nyAnalyse,
  demomodus,
  forKnappen,
  vedKnappen,
}: {
  /** Prefiks for id-ene: `<prefiks>-cv`, `<prefiks>-annonse`, `<prefiks>-tilstand`, `<prefiks>-fremdrift`. */
  prefiks: string;
  felter: readonly FeltOppsett[];
  /** Forespørselen når begge feltene har innhold. */
  lagForesporsel: () => AnalyseForesporsel;
  nyAnalyse: boolean;
  demomodus: boolean;
  /** Innhold mellom feltene og «Analyser». */
  forKnappen?: ReactNode;
  /** Innhold ved siden av «Analyser» (f.eks. en sekundærlenke). */
  vedKnappen?: ReactNode;
}) {
  const { tilstand, send } = useAnalyse();
  const { kjorer, feil, start } = useAnalyseKjoring();
  // Feltet som venter på noe (f.eks. en PDF som leses); da sendes ingen analyse.
  const [venter, setVenter] = useState<Skjemafelt | null>(null);
  const [tomme, setTomme] = useState<Record<Skjemafelt, boolean>>({ cv: false, annonse: false });
  // API-feilen som er avvist ved redigering; da vises den ikke lenger.
  const [avvist, setAvvist] = useState<Feil[] | null>(null);
  const cvFelt = useRef<HTMLTextAreaElement>(null);
  const annonseFelt = useRef<HTMLTextAreaElement>(null);
  const feilKort = useRef<HTMLDivElement>(null);
  const grenseKort = useRef<HTMLDivElement>(null);
  const rekkefolge = felter.map((f) => f.navn);
  const fokuser = (navn: Skjemafelt) => (navn === "cv" ? cvFelt : annonseFelt).current?.focus();
  const feltId = (navn: Skjemafelt) => `${prefiks}-${navn}`;

  const apiFeil = !kjorer && feil && feil !== avvist ? feil : null;
  const klientfeil = tomme.cv || tomme.annonse;
  const feltfeil = (navn: Skjemafelt): string | null => {
    if (tomme[navn]) return TOM[navn];
    if (klientfeil) return null;
    const f = apiFeil?.find((e) => gjelderFelt(e, navn));
    return f ? meldingFor(f) : null;
  };
  // Grensen på 20 kall i timen (NFR-12): «Analyser» er avslått med forklaringen over
  // knappen til studenten endrer et felt (redigering avviser feilen) eller forlater siden.
  const grense = apiFeil?.find((f) => f.kode === "GRENSE_TIME") ?? null;
  const grenseId = `${prefiks}-grense`;
  const kortFeil = klientfeil ? null : (apiFeil?.find((f) => !erFeltfeil(f) && f.kode !== "GRENSE_TIME") ?? null);
  const alleFeltfeil = rekkefolge
    .map((navn) => ({ navn, melding: feltfeil(navn) }))
    .filter((f): f is { navn: Skjemafelt; melding: string } => f.melding !== null);

  // Ny feil fra API-et: fokus til første felt med feil, ellers vis kortet (UJ-2).
  useEffect(() => {
    if (!feil) return;
    const forste = rekkefolge.find((navn) => feil.some((f) => gjelderFelt(f, navn)));
    if (forste) fokuser(forste);
    // «Analyser» blir avslått ved grensen; fokus flyttes til meldingen, ikke til <body>.
    else if (grenseKort.current) grenseKort.current.focus();
    else feilKort.current?.scrollIntoView({ block: "nearest" });
    // Rekkefølgen er fast for et skjema; bare en ny feil skal flytte fokus.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [feil]);

  function analyser() {
    if (kjorer || venter || grense) return;
    const nye = { cv: tilstand.cv.trim() === "", annonse: tilstand.annonse.trim() === "" };
    setTomme(nye);
    const forsteTomme = rekkefolge.find((navn) => nye[navn]);
    if (forsteTomme) {
      setAvvist(feil);
      fokuser(forsteTomme);
      return;
    }
    void start(lagForesporsel(), { nyAnalyse });
  }

  function vedInnsending(e: FormEvent) {
    e.preventDefault();
    analyser();
  }

  function vedEndring(navn: Skjemafelt, verdi: string) {
    send(navn === "cv" ? { type: "cv_endret", cv: verdi } : { type: "annonse_endret", annonse: verdi });
    if (apiFeil) setAvvist(feil);
    if (tomme[navn] && verdi.trim() !== "") setTomme((t) => ({ ...t, [navn]: false }));
  }

  function tilFelt(e: MouseEvent, navn: Skjemafelt) {
    e.preventDefault();
    fokuser(navn);
  }

  return (
    <form noValidate onSubmit={vedInnsending} className="mt-5 flex flex-col gap-4">
      {alleFeltfeil.length > 1 && (
        <div role="alert" className="rounded-xl border-2 border-gap bg-surface px-5 py-4 text-ink">
          {alleFeltfeil.map(({ navn, melding }, i) => (
            <p key={navn} className={"m-0 flex gap-2" + (i > 0 ? " mt-2" : "")}>
              <span aria-hidden="true" className="font-black text-gap">
                ✕
              </span>
              <a href={`#${feltId(navn)}`} onClick={(e) => tilFelt(e, navn)} className="font-extrabold text-accent">
                {melding}
              </a>
            </p>
          ))}
        </div>
      )}
      {kortFeil && (
        <div ref={feilKort}>
          {demomodus && kortFeil.kode === "BARE_TESTPAR" ? (
            <FeilKort
              id={`${prefiks}-tilstand`}
              melding={meldingFor(kortFeil)}
              handling="Velg et annet testpar"
              lenke="/"
            />
          ) : (
            <FeilKort
              id={`${prefiks}-tilstand`}
              melding={meldingFor(kortFeil)}
              // Ulike språk feiler likt ved nytt forsøk; studenten må endre en tekst (redigering fjerner kortet).
              vedHandling={kortFeil.kode === "SPRAK_ULIKT" ? undefined : analyser}
            />
          )}
        </div>
      )}

      {felter.map((f) => (
        <section
          key={f.navn}
          className="rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6"
        >
          <TekstFelt
            ref={f.navn === "cv" ? cvFelt : annonseFelt}
            id={feltId(f.navn)}
            etikett={f.etikett}
            hjelp={f.hjelp}
            verdi={f.navn === "cv" ? tilstand.cv : tilstand.annonse}
            lang={f.lang}
            maks={f.maks}
            skrivebeskyttet={kjorer || venter === f.navn}
            feil={feltfeil(f.navn)}
            vedEndring={(verdi) => vedEndring(f.navn, verdi)}
            merknad={f.merknad}
          >
            {typeof f.foran === "function"
              ? f.foran({
                  settVerdi: (verdi) => {
                    if (!kjorer) vedEndring(f.navn, verdi);
                  },
                  laast: kjorer,
                  settVenter: (v) => setVenter((naa) => (v ? f.navn : naa === f.navn ? null : naa)),
                })
              : f.foran}
          </TekstFelt>
        </section>
      ))}

      {forKnappen}

      {grense && (
        <div ref={grenseKort} tabIndex={-1}>
          <FeilKort id={grenseId} melding={meldingFor(grense)} />
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          disabled={grense !== null}
          aria-disabled={kjorer || venter !== null || undefined}
          aria-describedby={grense ? grenseId : kjorer ? `${prefiks}-fremdrift` : undefined}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default disabled:cursor-not-allowed disabled:opacity-60"
        >
          {kjorer ? "Analyserer…" : venter === "cv" ? "Venter på PDF-en…" : "Analyser"}
        </button>
        {vedKnappen}
      </div>
      {kjorer && <FremdriftKort id={`${prefiks}-fremdrift`} demomodus={demomodus} />}
    </form>
  );
}
