"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import type { AnalyseForesporsel, AnalyseResultat } from "@/lib/api";
import { nokkelordTekster } from "@/lib/endring";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { useAnalyseKjoring } from "@/lib/useAnalyseKjoring";
import { FeilKort } from "./FeilKort";
import { FremdriftKort } from "./FremdriftKort";
import { MAKS_ANNONSE, TekstFelt } from "./TekstFelt";

const CV_TOM = meldingFor({ kode: "TOM_TEKST", felt: "cv" });
const ANNONSE_TOM = meldingFor({ kode: "TOM_TEKST", felt: "annonse" });

type Skjemafelt = "cv" | "annonse";
const SKJEMAFELT: readonly Skjemafelt[] = ["cv", "annonse"];

/** Feil som hører til et felt og vises under det; alle andre (f.eks. BARE_TESTPAR) vises i kortet. */
const FELTKODER: readonly Feil["kode"][] = [
  "TOM_TEKST",
  "ANNONSE_FOR_LANG",
  "SPRAK_FOR_KORT",
  "SPRAK_IKKE_STOTTET",
  "INGEN_NOKKELORD",
];

const gjelderFelt = (f: Feil, navn: Skjemafelt) => f.felt === navn && FELTKODER.includes(f.kode);
const erFeltfeil = (f: Feil) => SKJEMAFELT.some((navn) => gjelderFelt(f, navn));

/**
 * Skjemaet for «Endre CV og analyser på nytt» (FR-10, FR-26; EXPERIENCE.md, Interaction
 * Primitives: Endre og analysere på nytt). CV og annonse står i økten og endres bare med
 * `cv_endret` og `annonse_endret`; `annonse_endret` tømmer tokenet. Så lenge tokenet finnes
 * (samme annonse), sendes nøkkelordene, tokenet og den forrige CV-en med, slik at API-et kan
 * gi `endring`; ellers sendes bare CV og annonse, og nye nøkkelord hentes.
 */
export function EndreSkjema({ resultat, demomodus }: { resultat: AnalyseResultat; demomodus: boolean }) {
  const { tilstand, send } = useAnalyse();
  const { kjorer, feil, start } = useAnalyseKjoring();
  const [tomme, setTomme] = useState<Record<Skjemafelt, boolean>>({ cv: false, annonse: false });
  // API-feilen som er avvist ved redigering; da vises den ikke lenger.
  const [avvist, setAvvist] = useState<Feil[] | null>(null);
  const cvFelt = useRef<HTMLTextAreaElement>(null);
  const annonseFelt = useRef<HTMLTextAreaElement>(null);
  const fokuser = (navn: Skjemafelt) => (navn === "cv" ? cvFelt : annonseFelt).current?.focus();
  const feilKort = useRef<HTMLDivElement>(null);
  const lang = resultat.sprak === "en" ? "en" : undefined;

  const apiFeil = !kjorer && feil && feil !== avvist ? feil : null;
  const feltApiFeil = (navn: Skjemafelt) => apiFeil?.find((f) => gjelderFelt(f, navn)) ?? null;
  const kortFeil = apiFeil?.find((f) => !erFeltfeil(f)) ?? null;
  const feltfeil: Record<Skjemafelt, string | null> = {
    cv: tomme.cv ? CV_TOM : feltApiFeil("cv") ? meldingFor(feltApiFeil("cv")!) : null,
    annonse: tomme.annonse
      ? ANNONSE_TOM
      : feltApiFeil("annonse")
        ? meldingFor(feltApiFeil("annonse")!)
        : null,
  };

  // Ny feil fra API-et: fokus til første felt med feil, ellers vis kortet (UJ-2).
  useEffect(() => {
    if (!feil) return;
    const forste = SKJEMAFELT.find((navn) => feil.some((f) => gjelderFelt(f, navn)));
    if (forste) fokuser(forste);
    else feilKort.current?.scrollIntoView({ block: "nearest" });
  }, [feil]);

  function analyser() {
    if (kjorer) return;
    const nye = { cv: tilstand.cv.trim() === "", annonse: tilstand.annonse.trim() === "" };
    setTomme(nye);
    if (nye.cv || nye.annonse) {
      setAvvist(feil);
      fokuser(nye.cv ? "cv" : "annonse");
      return;
    }
    const body: AnalyseForesporsel = { cv: tilstand.cv, annonse: tilstand.annonse };
    if (tilstand.nokkelord_token) {
      body.nokkelord = nokkelordTekster(resultat);
      body.nokkelord_token = tilstand.nokkelord_token;
      body.forrige_cv = resultat.cv;
    }
    void start(body, { nyAnalyse: true });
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

  const flereFeil = tomme.cv && tomme.annonse;

  return (
    <form noValidate onSubmit={vedInnsending} className="mt-5 flex flex-col gap-4">
      {flereFeil && (
        <div role="alert" className="rounded-xl border-2 border-gap bg-surface px-5 py-4 text-ink">
          <p className="m-0 flex gap-2">
            <span aria-hidden="true" className="font-black text-gap">
              ✕
            </span>
            <a href="#endre-cv" className="font-extrabold text-accent">
              {CV_TOM}
            </a>
          </p>
          <p className="m-0 mt-2 flex gap-2">
            <span aria-hidden="true" className="font-black text-gap">
              ✕
            </span>
            <a href="#endre-annonse" className="font-extrabold text-accent">
              {ANNONSE_TOM}
            </a>
          </p>
        </div>
      )}
      {kortFeil && !tomme.cv && !tomme.annonse && (
        <div ref={feilKort}>
          {kortFeil.kode === "BARE_TESTPAR" ? (
            <FeilKort id="endre-tilstand" melding={meldingFor(kortFeil)} handling="Velg et annet testpar" lenke="/" />
          ) : (
            <FeilKort id="endre-tilstand" melding={meldingFor(kortFeil)} vedHandling={analyser} />
          )}
        </div>
      )}

      <section className="rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6">
        <TekstFelt
          ref={cvFelt}
          id="endre-cv"
          etikett="CV"
          hjelp="Gjør endringene i CV-en, og analyser på nytt."
          verdi={tilstand.cv}
          lang={lang}
          skrivebeskyttet={kjorer}
          feil={feltfeil.cv}
          vedEndring={(cv) => vedEndring("cv", cv)}
        />
      </section>

      <section className="rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6">
        <TekstFelt
          ref={annonseFelt}
          id="endre-annonse"
          etikett="Stillingsannonse"
          hjelp="Endrer du annonsen, hentes nye nøkkelord."
          verdi={tilstand.annonse}
          lang={lang}
          maks={MAKS_ANNONSE}
          skrivebeskyttet={kjorer}
          feil={feltfeil.annonse}
          vedEndring={(annonse) => vedEndring("annonse", annonse)}
        />
      </section>

      <p aria-live="polite" className="m-0 font-extrabold text-ink" data-testid="nokkelord-status">
        {tilstand.nokkelord_token ? "Samme nøkkelord som sist" : "Annonsen er endret, så nye nøkkelord hentes"}
      </p>

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="submit"
          aria-disabled={kjorer || undefined}
          aria-describedby={kjorer ? "endre-fremdrift" : undefined}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
        >
          {kjorer ? "Analyserer…" : "Analyser"}
        </button>
        {demomodus && (
          <Link
            href="/"
            className="inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent no-underline"
          >
            Velg et annet testpar
          </Link>
        )}
      </div>
      {kjorer && <FremdriftKort id="endre-fremdrift" demomodus={demomodus} />}
    </form>
  );
}
