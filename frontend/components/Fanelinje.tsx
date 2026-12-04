"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { useKonto } from "@/lib/KontoKontekst";
import { loggInnSti, naavaerendeSti, vanligKlikk } from "@/lib/konto";
import {
  FORBEDRE_STI,
  HISTORIKK_STI,
  LOGG_INN_STI,
  MINE_DATA_STI,
  REGISTRER_STI,
  SCOREREGEL_STI,
} from "@/lib/stier";

/** Ikonene fra mockupen key-mobil-navigasjon (24 × 24, strek i tekstfargen). */
const IKON: Record<"analyse" | "logg-inn" | "historikk" | "mine-data", ReactNode> = {
  analyse: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="M21 21l-5-5" />
    </>
  ),
  "logg-inn": <path d="M10 17l5-5-5-5M15 12H3M15 4h4a2 2 0 012 2v12a2 2 0 01-2 2h-4" />,
  historikk: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  "mine-data": (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21a8 8 0 0116 0" />
    </>
  ),
};

interface Fane {
  href: string;
  etikett: string;
  ikon: keyof typeof IKON;
  /** Stiene der fanen er aktiv. */
  aktivPa: readonly string[];
}

const ANALYSE: Fane = {
  href: "/",
  etikett: "Analyse",
  ikon: "analyse",
  aktivPa: ["/", "/resultat", FORBEDRE_STI, SCOREREGEL_STI],
};

/**
 * Utlogget: «Analyse» og «Logg inn» (EXPERIENCE.md, Navigasjon). Resultat, Forbedre og
 * «Slik regnes scoren» hører til Analyse (scoreregelen har ingen egen fane); Registrer nås
 * fra «Logg inn» og holder den fanen aktiv.
 */
const FANER_UTLOGGET: readonly Fane[] = [
  ANALYSE,
  { href: LOGG_INN_STI, etikett: "Logg inn", ikon: "logg-inn", aktivPa: [LOGG_INN_STI, REGISTRER_STI] },
];

/** Innlogget: «Analyse», «Historikk» og «Mine data». */
const FANER_INNLOGGET: readonly Fane[] = [
  ANALYSE,
  { href: HISTORIKK_STI, etikett: "Historikk", ikon: "historikk", aktivPa: [HISTORIKK_STI] },
  { href: MINE_DATA_STI, etikett: "Mine data", ikon: "mine-data", aktivPa: [MINE_DATA_STI] },
];

/** Før vi vet hvem som er innlogget: bare «Analyse», så ingen fane blinker. */
const FANER_UKJENT: readonly Fane[] = [ANALYSE];

/**
 * Fanelinjen (DESIGN.md, bottom-tab-bar): bare under 700 px containerbredde, fast nederst,
 * 64 px høy, `surface` med 2 px øvre kant i `line-strong`. Hver fane har ikon over etikett
 * og er minst 44 px. Aktiv fane: accent, fet etikett og avrundet `canvas`-flate bak ikonet
 * (ikke bare farge). Fanene er en liste av lenker, ikke ARIA-faner, siden de bytter side.
 */
export function Fanelinje() {
  // Uten skråstrek på slutten, så «/resultat/» treffer som «/resultat».
  const sti = usePathname().replace(/\/+$/, "") || "/";
  const router = useRouter();
  // Før vi vet hvem som er innlogget, vises bare «Analyse» (ingen «Logg inn» som blinker).
  const { konto, lastet } = useKonto();
  const faner = !lastet ? FANER_UKJENT : konto ? FANER_INNLOGGET : FANER_UTLOGGET;

  return (
    <nav
      aria-label="Fanelinje"
      className="fixed inset-x-0 bottom-0 z-20 border-t-2 border-line-strong bg-surface pb-[env(safe-area-inset-bottom)] @bred:hidden"
    >
      {/* 64 px med den øvre kanten. */}
      <ul className="m-0 flex h-[calc(4rem-2px)] list-none p-0">
        {faner.map((fane) => {
          const aktiv = fane.aktivPa.includes(sti);
          return (
            <li key={fane.href} className="flex flex-1">
              <Link
                // «Logg inn» tar med siden studenten står på, så innloggingen fører tilbake dit.
                href={fane.href === LOGG_INN_STI ? loggInnSti(sti) : fane.href}
                aria-current={aktiv ? "page" : undefined}
                onClick={(e) => {
                  // Målet tar med søk og anker, som `href` (tegnet på tjeneren) ikke kjenner.
                  if (fane.href !== LOGG_INN_STI || aktiv || !vanligKlikk(e)) return;
                  e.preventDefault();
                  router.push(loggInnSti(naavaerendeSti()));
                }}
                className="group flex min-h-tap flex-1 flex-col items-center justify-center gap-[2px] py-[6px] text-status-label text-ink-muted no-underline aria-[current=page]:font-black aria-[current=page]:text-accent"
              >
                <span className="grid h-[30px] w-14 place-items-center rounded-full group-aria-[current=page]:bg-canvas">
                  <svg
                    aria-hidden="true"
                    viewBox="0 0 24 24"
                    className="size-[22px] fill-none stroke-current [stroke-linecap:round] [stroke-linejoin:round] [stroke-width:2]"
                  >
                    {IKON[fane.ikon]}
                  </svg>
                </span>
                {fane.etikett}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
