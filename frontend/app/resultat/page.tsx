"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { EndringKort } from "@/components/EndringKort";
import { GapKort } from "@/components/GapKort";
import { KiPille } from "@/components/KiPille";
import { KlassifiseringsGruppe } from "@/components/KlassifiseringsGruppe";
import { KodePille } from "@/components/KodePille";
import { LagreKnapp } from "@/components/LagreKnapp";
import { RingScore } from "@/components/RingScore";
import { StatFliser } from "@/components/StatFliser";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import { MERKNADER } from "@/lib/meldinger";
import { STATUSER } from "@/lib/statusvisning";
import { FORBEDRE_STI, SCOREREGEL_STI } from "@/lib/stier";

const RESULTAT_OVERSKRIFT = "Slik treffer CV-en din annonsen";

/**
 * Resultat (EXPERIENCE.md, Skisse av resultatsiden). Alt vises rett fra
 * `AnalyseResultat` i økten; ingen utregning, ingen tekstsøk og ingen nye kall her.
 * Uten resultat i økten, for eksempel etter ny innlasting, sendes brukeren stille
 * tilbake til Analyse (FR-10).
 */
export default function Resultat() {
  const { tilstand } = useAnalyse();
  const router = useRouter();
  const resultat = tilstand.resultat;

  useEffect(() => {
    if (!resultat) router.replace("/");
  }, [resultat, router]);

  if (!resultat) return null;

  const lang = resultat.sprak === "en" ? "en" : undefined;

  return (
    <>
      <h1 className="mt-2 mb-2 text-display-mobil @bred:text-display">{RESULTAT_OVERSKRIFT}</h1>
      <p lang={lang} className="m-0 text-lead text-ink-muted [overflow-wrap:anywhere]">
        {resultat.stillingstittel}
      </p>

      <EndringKort resultat={resultat} nyAnalyse={tilstand.ny_analyse} />

      <section
        aria-label="Score og fordeling"
        className="mt-5 grid grid-cols-1 gap-4 @bred:grid-cols-[260px_1fr]"
      >
        <div className="flex flex-col items-center gap-3 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6">
          <RingScore score={resultat.score} fordeling={resultat.fordeling} />
          <KodePille />
        </div>
        <div className="flex flex-col items-start justify-center gap-3 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6">
          <div className="w-full">
            <StatFliser fordeling={resultat.fordeling} />
          </div>
          <KodePille />
        </div>
      </section>

      <section aria-labelledby="nokkelord-tittel" className="mt-7">
        <div className="flex flex-wrap items-center gap-3">
          <h2 id="nokkelord-tittel" className="m-0 text-group-title text-ink">
            Nøkkelord fra annonsen
          </h2>
          <KiPille />
        </div>
        {resultat.merknader.includes("FA_NOKKELORD") && (
          <p className="m-0 mt-2 text-lead text-ink-muted">{MERKNADER.FA_NOKKELORD}</p>
        )}
        <div className="mt-3 flex flex-col gap-4">
          {STATUSER.map((status) => {
            const antall = resultat.fordeling[status];
            if (antall === 0) return null;
            return (
              <KlassifiseringsGruppe
                key={status}
                status={status}
                antall={antall}
                nokkelord={resultat.nokkelord.filter((ord) => ord.klassifisering === status)}
                lang={lang}
              />
            );
          })}
        </div>
      </section>

      <div className="mt-5">
        <GapKort resultat={resultat} />
      </div>

      <div className="mt-7 flex flex-wrap items-center gap-3">
        <Link
          href="/?endre=1"
          className="inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-center text-button text-on-accent no-underline"
        >
          Endre CV og analyser på nytt
        </Link>
        {/* Alltid synlig; når trinn 2 ikke kan svare (demomodus, endret CV, FR-26), viser
            Forbedre demolåsen. */}
        <Link
          href={FORBEDRE_STI}
          className="inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-center text-button text-accent no-underline"
        >
          Forbedre CV og brev
        </Link>
      </div>
      {/* Lagre (FR-19): utlogget går den til Logg inn og tilbake hit. */}
      <LagreKnapp className="mt-3">
        <Link
          href={SCOREREGEL_STI}
          className="inline-flex min-h-tap items-center font-extrabold text-accent no-underline hover:underline focus-visible:underline"
        >
          Slik regnes scoren
        </Link>
      </LagreKnapp>
    </>
  );
}
