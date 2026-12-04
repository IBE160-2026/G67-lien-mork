"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useKonto } from "@/lib/KontoKontekst";
import {
  FORBEDRE_STI,
  HISTORIKK_STI,
  LOGG_INN_STI,
  MINE_DATA_STI,
  REGISTRER_STI,
  SCOREREGEL_STI,
} from "@/lib/stier";
import { Meny } from "./Meny";

/** Konteksttekst i pillen for hver skjerm. Nye skjermer legges til her. */
const KONTEKST: Record<string, string> = {
  "/": "Analyse",
  "/resultat": "Resultat",
  [SCOREREGEL_STI]: "Scoren",
  [FORBEDRE_STI]: "Trinn 2 · Forbedre",
  [LOGG_INN_STI]: "Konto",
  [REGISTRER_STI]: "Konto",
  [HISTORIKK_STI]: "Historikk",
  [MINE_DATA_STI]: "Mine data",
};

/** Navigasjonslenke i toppfeltet; vises fra 700 px containerbredde. */
const NAVLENKE =
  "hidden min-h-tap items-center rounded-full border-2 border-transparent px-4 font-extrabold whitespace-nowrap text-accent no-underline hover:underline focus-visible:underline @bred:inline-flex aria-[current=page]:border-line-strong aria-[current=page]:bg-surface aria-[current=page]:text-ink aria-[current=page]:no-underline";

/**
 * Toppfeltet (DESIGN.md, top-bar): ordmerket «Seksti-sju», konteksttekst som pille,
 * lenkene «Analyse», «Historikk» og «Mine data» (bare innlogget) og «Slik regnes scoren» fra 700 px
 * containerbredde og «Meny».
 * Under 700 px navigerer fanelinjen nederst (`Fanelinje`); «Logg inn» ligger i menyen.
 */
export function TopBar() {
  const sti = usePathname();
  const { konto } = useKonto();
  const kontekst = KONTEKST[sti];
  // Resultat og Forbedre er undersider av Analyse og holder «Analyse» aktiv (EXPERIENCE.md).
  const paAnalyse = sti === "/" || sti === "/resultat" || sti === FORBEDRE_STI;

  return (
    <header className="relative flex items-center justify-between gap-3 px-5 py-4 @bred:px-side-pad @bred:py-5">
      <div className="flex min-w-0 items-center gap-3">
        <span className="text-wordmark whitespace-nowrap">Seksti-sju</span>
        {kontekst && (
          <span className="rounded-full border-2 border-line-strong bg-surface px-[14px] py-[5px] text-[0.8125rem] font-bold whitespace-nowrap">
            {kontekst}
          </span>
        )}
      </div>
      <nav aria-label="Hovednavigasjon" className="flex items-center gap-2">
        <Link href="/" aria-current={paAnalyse ? "page" : undefined} className={NAVLENKE}>
          Analyse
        </Link>
        {konto && (
          <Link
            href={HISTORIKK_STI}
            aria-current={sti === HISTORIKK_STI ? "page" : undefined}
            className={NAVLENKE}
          >
            Historikk
          </Link>
        )}
        {konto && (
          <Link
            href={MINE_DATA_STI}
            aria-current={sti === MINE_DATA_STI ? "page" : undefined}
            className={NAVLENKE}
          >
            Mine data
          </Link>
        )}
        <Link
          href={SCOREREGEL_STI}
          aria-current={sti === SCOREREGEL_STI ? "page" : undefined}
          className={NAVLENKE}
        >
          Slik regnes scoren
        </Link>
        <Meny />
      </nav>
    </header>
  );
}
