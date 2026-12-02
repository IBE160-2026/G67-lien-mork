import type { AnalyseResultat } from "@/lib/api";
import { endredeLinjer, scoreDelta } from "@/lib/endring";
import { TilstandsKort } from "./TilstandsKort";

/**
 * Tilstandskortet etter en ny analyse (FR-10; EXPERIENCE.md, Suksess: ny score):
 * om nøkkelordene ble gjenbrukt, deltaet fra `endring` og nøkkelordene som endret status.
 * «Samme nøkkelord som sist» vises bare sammen med `endring`; «Nye nøkkelord fra annonsen»
 * når en ny analyse ikke gjenbrukte nøkkelordene.
 */
export function EndringKort({ resultat, nyAnalyse }: { resultat: AnalyseResultat; nyAnalyse: boolean }) {
  const { endring, nokkelord_gjenbrukt: gjenbrukt } = resultat;
  const vis = gjenbrukt ? endring !== null : nyAnalyse || endring !== null;
  if (!vis) return null;

  const lang = resultat.sprak === "en" ? "en" : undefined;
  const delta = endring ? scoreDelta(endring.forrige_score, endring.ny_score) : null;
  const linjer = endring ? endredeLinjer(endring, resultat.nokkelord) : [];

  return (
    <section aria-label="Endring fra forrige analyse" className="mt-5" data-testid="endring-kort">
      <TilstandsKort>
        <p className="m-0 font-extrabold" data-testid="nokkelord-kilde">
          {gjenbrukt ? "Samme nøkkelord som sist" : "Nye nøkkelord fra annonsen"}
        </p>
        {delta && (
          <p
            className="m-0 mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1 font-semibold"
            data-testid="score-delta"
          >
            <span>
              Forrige analyse <b className="text-stat-number-mobil">{delta.forrige}</b>
            </span>{" "}
            <span aria-hidden="true" className="font-black">
              →
            </span>{" "}
            <span>
              Ny analyse <b className="text-stat-number-mobil">{delta.ny}</b>,
            </span>{" "}
            <span className="font-black">{delta.endringTekst}</span>
          </p>
        )}
        {linjer.length > 0 && (
          <>
            <p className="m-0 mt-3 text-note text-ink-muted">Nøkkelord som endret status:</p>
            <ul className="m-0 mt-1 list-none p-0" aria-label="Nøkkelord som endret status">
              {linjer.map((linje) => (
                <li key={linje.indeks} className="py-[2px] font-bold [overflow-wrap:anywhere]">
                  <span lang={lang}>{linje.nokkelord}</span>: {linje.fra} → {linje.til}
                </li>
              ))}
            </ul>
          </>
        )}
      </TilstandsKort>
    </section>
  );
}
