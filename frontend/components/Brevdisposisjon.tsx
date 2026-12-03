"use client";

import type { BrevdisposisjonUt, Setning, Sitat } from "@/lib/api";
import { brevdisposisjonTekst, DISPOSISJON_DELER, sitatTekst } from "@/lib/kopiering";
import { KiPille } from "./KiPille";
import { KopierKnapp } from "./KopierKnapp";
import { MarkertSetning } from "./MarkertSetning";

/**
 * Setningene i én del av brevdisposisjonen eller ett avsnitt i brevutkastet. En setning
 * som nevner et nøkkelord som er Ikke funnet (`markert_nokkelord` fra API-et), vises som
 * `MarkertSetning` (FR-14). Frontend søker aldri i teksten.
 */
export function Setninger({ setninger, lang }: { setninger: Setning[]; lang?: string }) {
  return (
    <>
      {setninger.map((setning, i) =>
        setning.markert_nokkelord ? (
          <MarkertSetning
            key={i}
            tekst={setning.tekst}
            nokkelord={setning.markert_nokkelord}
            lang={lang}
          />
        ) : (
          <span key={i} lang={lang}>
            {i > 0 && " "}
            {setning.tekst}
          </span>
        ),
      )}
    </>
  );
}

/** «Bygger på: «…», «…» og «…»» med sitatene fra CV-en som ren tekst. */
export function ByggerPa({ sitater, lang }: { sitater: Sitat[]; lang?: string }) {
  return (
    <p className="m-0 mt-1 text-note text-ink-muted">
      Bygger på:{" "}
      {sitater.map((sitat, j) => (
        <span key={j}>
          {j > 0 && (j === sitater.length - 1 ? " og " : ", ")}«
          <span lang={lang}>{sitatTekst(sitat)}</span>»
        </span>
      ))}
    </p>
  );
}

const DELER = [
  { nokkel: "innledning", navn: DISPOSISJON_DELER.innledning },
  { nokkel: "motivasjon", navn: DISPOSISJON_DELER.motivasjon },
] as const;

/**
 * Brevdisposisjonen (EXPERIENCE.md, Brevdisposisjon; key-forbedre-mockupen): fire
 * merkede deler i en nummerert liste. Hvert erfaringspunkt viser sitatene fra CV-en det
 * bygger på. «Kopier» kopierer hele disposisjonen som ren tekst, uten «Bygger på» og
 * uten markering (FR-16).
 */
export function Brevdisposisjon({
  disposisjon,
  lang,
}: {
  disposisjon: BrevdisposisjonUt;
  lang?: string;
}) {
  return (
    <section
      aria-labelledby="brevdisposisjon-tittel"
      className="mt-4 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <h2 id="brevdisposisjon-tittel" className="m-0 text-group-title text-ink">
            Brevdisposisjon
          </h2>
          <KiPille />
        </div>
        <KopierKnapp
          etikett="Kopier"
          navn="Kopier brevdisposisjonen"
          tekst={() => brevdisposisjonTekst(disposisjon)}
        />
      </div>
      <ol className="m-0 mt-3 list-decimal pl-[26px] [overflow-wrap:anywhere]">
        {DELER.map(({ nokkel, navn }) => (
          <li key={nokkel} className="py-2">
            <h3 className="m-0 text-item-title text-ink">{navn}</h3>
            <p className="m-0 mt-1 font-semibold">
              <Setninger setninger={disposisjon[nokkel]} lang={lang} />
            </p>
          </li>
        ))}
        <li className="py-2">
          <h3 className="m-0 text-item-title text-ink">{DISPOSISJON_DELER.relevant_erfaring}</h3>
          <ul className="m-0 mt-1 list-disc pl-5">
            {disposisjon.relevant_erfaring.map((punkt, i) => (
              <li key={i} className="py-1">
                <p className="m-0 font-semibold">
                  <Setninger setninger={punkt.setninger} lang={lang} />
                </p>
                <ByggerPa sitater={punkt.sitater} lang={lang} />
              </li>
            ))}
          </ul>
        </li>
        <li className="py-2">
          <h3 className="m-0 text-item-title text-ink">{DISPOSISJON_DELER.avslutning}</h3>
          <p className="m-0 mt-1 font-semibold">
            <Setninger setninger={disposisjon.avslutning} lang={lang} />
          </p>
        </li>
      </ol>
    </section>
  );
}
