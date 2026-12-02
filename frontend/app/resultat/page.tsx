"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { KodePille } from "@/components/KodePille";
import { useAnalyse } from "@/lib/AnalyseKontekst";

const RESULTAT_OVERSKRIFT = "Slik treffer CV-en din annonsen";

/**
 * Resultat (minimal; story 1.8 fyller ut siden). Uten resultat i økten, for eksempel
 * etter ny innlasting, sendes brukeren stille tilbake til Analyse (FR-10).
 */
export default function Resultat() {
  const { tilstand } = useAnalyse();
  const router = useRouter();
  const resultat = tilstand.resultat;

  useEffect(() => {
    if (!resultat) router.replace("/");
  }, [resultat, router]);

  if (!resultat) return null;

  return (
    <>
      <h1 className="mt-2 mb-2 text-display-mobil @bred:text-display">{RESULTAT_OVERSKRIFT}</h1>
      <p
        lang={resultat.sprak === "en" ? "en" : undefined}
        className="m-0 text-lead text-ink-muted [overflow-wrap:anywhere]"
      >
        {resultat.stillingstittel}
      </p>
      <section
        aria-label="Score"
        className="mt-5 flex flex-wrap items-center gap-4 rounded-card border-2 border-line bg-surface p-5 @bred:p-6"
      >
        <p className="m-0 flex items-baseline gap-2">
          <span className="text-ring-number">{resultat.score}</span>{" "}
          <span className="text-lead text-ink-muted">av 100</span>
        </p>
        <KodePille />
      </section>
    </>
  );
}
