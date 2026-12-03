import type { BrevdisposisjonUt, Setning } from "@/lib/api";
import { sitatTekst } from "@/lib/kopiering";
import { markertSetningTekst } from "@/lib/meldinger";
import { KiPille } from "./KiPille";

/**
 * Setningene i én del av brevdisposisjonen. En setning som nevner et nøkkelord som er
 * Ikke funnet (`markert_nokkelord` fra API-et), vises på `partial`-flaten med ⚠ og
 * forklaringen (FR-14; DESIGN.md, flagged-sentence). Frontend søker aldri i teksten.
 */
function Setninger({ setninger, lang }: { setninger: Setning[]; lang?: string }) {
  return (
    <>
      {setninger.map((setning, i) =>
        setning.markert_nokkelord ? (
          <span
            key={i}
            className="mt-2 block rounded-md border-2 border-partial px-3 py-2"
          >
            <span lang={lang} className="block">
              {setning.tekst}
            </span>
            <span className="mt-2 flex items-start gap-2 rounded-sm bg-partial-bg px-3 py-2 text-quote font-extrabold text-partial">
              <span aria-hidden="true">⚠</span>
              <span>{markertSetningTekst(setning.markert_nokkelord)}</span>
            </span>
          </span>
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

const DELER = [
  { nokkel: "innledning", navn: "Innledning" },
  { nokkel: "motivasjon", navn: "Motivasjon" },
] as const;

/**
 * Brevdisposisjonen (EXPERIENCE.md, Brevdisposisjon; key-forbedre-mockupen): fire
 * merkede deler i en nummerert liste. Hvert erfaringspunkt viser sitatene fra CV-en det
 * bygger på. «Kopier» kommer i story 3.4.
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
      <div className="flex flex-wrap items-center gap-3">
        <h2 id="brevdisposisjon-tittel" className="m-0 text-group-title text-ink">
          Brevdisposisjon
        </h2>
        <KiPille />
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
          <h3 className="m-0 text-item-title text-ink">Relevant erfaring</h3>
          <ul className="m-0 mt-1 list-disc pl-5">
            {disposisjon.relevant_erfaring.map((punkt, i) => (
              <li key={i} className="py-1">
                <p className="m-0 font-semibold">
                  <Setninger setninger={punkt.setninger} lang={lang} />
                </p>
                <p className="m-0 mt-1 text-note text-ink-muted">
                  Bygger på:{" "}
                  {punkt.sitater.map((sitat, j) => (
                    <span key={j}>
                      {j > 0 && (j === punkt.sitater.length - 1 ? " og " : ", ")}«
                      <span lang={lang}>{sitatTekst(sitat)}</span>»
                    </span>
                  ))}
                </p>
              </li>
            ))}
          </ul>
        </li>
        <li className="py-2">
          <h3 className="m-0 text-item-title text-ink">Avslutning</h3>
          <p className="m-0 mt-1 font-semibold">
            <Setninger setninger={disposisjon.avslutning} lang={lang} />
          </p>
        </li>
      </ol>
    </section>
  );
}
