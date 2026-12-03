import type { Metadata } from "next";
import type { ReactNode } from "react";
import { KiPille } from "@/components/KiPille";
import { KodePille } from "@/components/KodePille";
import { IKKE_FUNNET_TEKST } from "@/components/NokkelordKort";
import { StatusMerke } from "@/components/StatusMerke";
import type { Klassifisering } from "@/lib/api";

export const metadata: Metadata = {
  title: "Slik regnes scoren – Seksti-sju",
};

const KORT = "rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6";
const SEKSJONSTITTEL = "m-0 text-heading text-ink";
const FORMEL = "m-0 rounded-md bg-canvas px-4 py-3 font-mono text-mono text-ink [overflow-wrap:anywhere]";

/** Uthevet ord i et eksempel, som sitatet på Resultat (DESIGN.md, quote). */
function Uthevet({ children }: { children: ReactNode }) {
  return (
    <mark className="bg-transparent font-black text-current underline decoration-2 underline-offset-2">
      {children}
    </mark>
  );
}

const KLASSIFISERINGER: { status: Klassifisering; forklaring: string; eksempler: ReactNode[] }[] = [
  {
    status: "treff",
    forklaring:
      "Nøkkelordet står i CV-en som et helt ord. Store og små bokstaver spiller ingen rolle, og enkle bøyninger av samme ord teller også. Er nøkkelordet norsk, ett ord og minst fem bokstaver langt, teller det også når det er første eller siste del av et sammensatt ord.",
    eksempler: [
      <>
        «prosjekt» i «ledet <Uthevet>prosjektet</Uthevet>»
      </>,
      <>
        «matematikk» i «<Uthevet>matematikk</Uthevet>didaktikk»
      </>,
    ],
  },
  {
    status: "delvis_treff",
    forklaring:
      "Et synonym eller en forkortelse for nøkkelordet står i CV-en. Synonymene kommer fra en kort, fast liste i Seksti-sju, og de gjelder bare innenfor samme språk.",
    eksempler: [
      <>
        «<Uthevet>Excel</Uthevet>» i CV-en for «Microsoft Excel» i annonsen
      </>,
      <>
        «
        <Uthevet>
          <span lang="en">JS</span>
        </Uthevet>
        » i en engelsk CV for «<span lang="en">JavaScript</span>» i en engelsk annonse
      </>,
    ],
  },
  {
    status: "ikke_funnet",
    forklaring: IKKE_FUNNET_TEKST,
    eksempler: [<>«prosjektledelse» når CV-en bare har «prosjektlederen», som er et annet ord</>],
  },
];

/**
 * «Slik regnes scoren» (FR-9, EXPERIENCE.md): de tre klassifiseringene, formelen,
 * et regneeksempel, at scoren er Seksti-sjus egen regel, og hva KI- og Kode-merkene
 * betyr. Statisk innhold: ingen utregning og ingen kall. Tallene i eksemplet er fast tekst.
 */
export default function SlikRegnesScoren() {
  return (
    <>
      <h1 className="mt-2 mb-2 text-display-mobil @bred:text-display">Slik regnes scoren</h1>
      <p className="m-0 text-lead text-ink-muted">
        Seksti-sju henter nøkkelord fra stillingsannonsen og ser etter hvert av dem i CV-en din. Hvert
        nøkkelord får én av tre klassifiseringer, og scoren regnes ut fra dem.
      </p>

      <div className="mt-5 flex flex-col gap-4">
        <section aria-labelledby="klassifiseringer-tittel" className={KORT}>
          <h2 id="klassifiseringer-tittel" className={SEKSJONSTITTEL}>
            Tre klassifiseringer
          </h2>
          <ul className="m-0 mt-4 flex list-none flex-col gap-3 p-0">
            {KLASSIFISERINGER.map(({ status, forklaring, eksempler }) => (
              <li key={status} className="min-w-0 rounded-md bg-canvas px-[14px] py-4">
                <StatusMerke status={status} />
                <p className="m-0 mt-2">{forklaring}</p>
                {eksempler.map((eksempel, i) => (
                  <p key={i} className="m-0 mt-1 text-quote text-ink [overflow-wrap:anywhere]">
                    <span className="font-extrabold">Eksempel:</span> {eksempel}
                  </p>
                ))}
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="formel-tittel" className={KORT}>
          <div className="flex flex-wrap items-center gap-3">
            <h2 id="formel-tittel" className={SEKSJONSTITTEL}>
              Formelen
            </h2>
            <KodePille />
          </div>
          <p className="m-0 mt-3">
            Treff teller helt, Delvis treff teller halvt, og Ikke funnet teller ikke. Hvert nøkkelord
            telles bare én gang, og Treff går foran Delvis treff. Scoren er et helt tall fra 0 til 100.
            Finner vi ingen nøkkelord i annonsen, vises ingen score.
          </p>
          <p className={`${FORMEL} mt-3`} data-testid="formel">
            Score = (Treff + 0,5 × Delvis treff) ÷ antall nøkkelord × 100, rundet til nærmeste hele tall
            (halvveis rundes opp)
          </p>
        </section>

        <section aria-labelledby="eksempel-tittel" className={KORT}>
          <h2 id="eksempel-tittel" className={SEKSJONSTITTEL}>
            Regneeksempel
          </h2>
          <p className="m-0 mt-3" data-testid="regneeksempel">
            12 nøkkelord, 7 Treff og 1 Delvis treff: (7 + 0,5) ÷ 12 × 100 = 62,5, som blir{" "}
            <b className="font-black">63</b>.
          </p>
          <p className="m-0 mt-2 text-note text-ink-muted">
            62,5 ligger midt mellom 62 og 63, og halvveis rundes opp.
          </p>
        </section>

        <section aria-labelledby="egen-regel-tittel" className={KORT}>
          <h2 id="egen-regel-tittel" className={SEKSJONSTITTEL}>
            Scoren er Seksti-sjus egen regel
          </h2>
          <p className="m-0 mt-3" data-testid="ats-forklaring">
            Regelen over er laget for Seksti-sju. Den viser hvordan sortering på nøkkelord fungerer i
            prinsippet, ikke hvordan en arbeidsgiver vil vurdere deg. Ekte ATS-er (rekrutteringssystemer
            som sorterer søknader) er ulike, og reglene deres er ikke offentlige.
          </p>
          <p className="m-0 mt-2">
            Bruk scoren til å se hva som mangler i CV-en, ikke som en spådom om hvordan søknaden din blir
            sortert.
          </p>
        </section>

        <section aria-labelledby="merker-tittel" className={KORT}>
          <h2 id="merker-tittel" className={SEKSJONSTITTEL}>
            Merkene KI og Kode
          </h2>
          <p className="m-0 mt-3">På resultatsiden viser to merker hvor svaret kommer fra.</p>
          <dl className="m-0 mt-3 flex flex-col gap-3">
            <div className="min-w-0 rounded-md bg-canvas px-[14px] py-4">
              <dt>
                <KiPille />
              </dt>
              <dd className="m-0 mt-2">
                Nøkkelordene er plukket ut fra stillingsannonsen av språkmodellen, en KI som leser og
                skriver tekst. Den stiplede kanten betyr at svaret kan variere.
              </dd>
            </div>
            <div className="min-w-0 rounded-md bg-canvas px-[14px] py-4">
              <dt>
                <KodePille />
              </dt>
              <dd className="m-0 mt-2">
                Klassifiseringen og scoren er regnet ut av vanlig kode, etter regelen på denne siden.
                Samme CV og samme nøkkelord gir samme svar hver gang.
              </dd>
            </div>
          </dl>
        </section>
      </div>
    </>
  );
}
