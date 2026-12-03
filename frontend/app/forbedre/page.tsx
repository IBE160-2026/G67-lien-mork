"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type RefObject } from "react";
import { Brevdisposisjon } from "@/components/Brevdisposisjon";
import { FeilKort } from "@/components/FeilKort";
import { ForslagKort } from "@/components/ForslagKort";
import { FORBEDRE_FREMDRIFT, FremdriftKort } from "@/components/FremdriftKort";
import { KiInfoKort } from "@/components/KiInfoKort";
import { KiPille } from "@/components/KiPille";
import { KodePille } from "@/components/KodePille";
import { SkrivemodusVelger } from "@/components/SkrivemodusVelger";
import { SporsmalKort } from "@/components/SporsmalKort";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import type { AnalyseResultat, ForbedreForesporsel, ForbedreSvar, Skrivemodus } from "@/lib/api";
import { meldingFor } from "@/lib/meldinger";
import { hentStatus, modellNavn, type Status } from "@/lib/status";
import { useForbedreKjoring } from "@/lib/useForbedreKjoring";

const KORT = "mt-4 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6";

/** Brukes til KI-informasjonen før `GET /api/status` har svart. */
const STANDARD_MODELL = "claude-haiku-5-5";

const RESULTAT_STI = "/resultat";

/** Forespørselen bygges bare av analyseresultatet i økten: tekstene, nøkkelordene og tokenet. */
function foresporsel(resultat: AnalyseResultat, skrivemodus: Skrivemodus): ForbedreForesporsel {
  return {
    cv: resultat.cv,
    annonse: resultat.annonse,
    nokkelord: resultat.nokkelord.map((ord) => ord.tekst),
    nokkelord_token: resultat.nokkelord_token,
    skrivemodus,
  };
}

/**
 * Forbedre (trinn 2; EXPERIENCE.md, UJ-3; key-forbedre-mockupen). Studenten velger
 * skrivemodus og lager forslag. Før første generering i økten vises KI-informasjonen
 * (FR-11). Svaret vises først når API-et har svart, altså etter sitatkontrollen (FR-15),
 * og lagres i økten med `trinn2_fullfort`. Uten resultat i økten sendes brukeren stille
 * tilbake til Analyse; når trinn 2 ikke kan svare for analysen (`trinn2_tilgjengelig`),
 * tilbake til Resultat (story 3.4 erstatter dette med demolåsen).
 */
export default function Forbedre() {
  const { tilstand, send } = useAnalyse();
  const router = useRouter();
  const resultat = tilstand.resultat;
  const [skrivemodus, setSkrivemodus] = useState<Skrivemodus>("foresla");
  const [visKiInfo, setVisKiInfo] = useState(false);
  // `undefined` til `GET /api/status` har svart; `null` når kallet feilet (normal modus-tekst).
  const [status, setStatus] = useState<Status | null | undefined>(undefined);
  const { kjorer, feil, start, provIgjen } = useForbedreKjoring();
  const kiInfo = useRef<HTMLElement>(null);
  const forsteResultat = useRef<HTMLHeadingElement>(null);
  const feilKort = useRef<HTMLDivElement>(null);
  const tilgjengelig = resultat?.trinn2_tilgjengelig ?? false;

  useEffect(() => {
    if (!resultat) router.replace("/");
    else if (!tilgjengelig) router.replace(RESULTAT_STI);
  }, [resultat, tilgjengelig, router]);

  useEffect(() => {
    const avbryt = new AbortController();
    hentStatus(avbryt.signal).then((svar) => {
      if (!avbryt.signal.aborted) setStatus(svar);
    });
    return () => avbryt.abort();
  }, []);

  useEffect(() => {
    if (visKiInfo) kiInfo.current?.focus();
  }, [visKiInfo]);

  if (!resultat || !tilgjengelig) return null;

  const lang = resultat.sprak === "en" ? "en" : undefined;
  const demomodus = status?.demomodus ?? false;

  const statusKjent = status !== undefined;

  const ferdig = (ok: boolean) => {
    // Svaret er i økten: fokus til første resultatoverskrift; ved feil til feilkortet
    // (EXPERIENCE.md, Fokus).
    requestAnimationFrame(() => (ok ? forsteResultat : feilKort).current?.focus());
  };

  const generer = () => {
    void start(foresporsel(resultat, skrivemodus)).then(ferdig);
  };

  const lagForslag = () => {
    // KI-informasjonen avhenger av modusen; ingenting kjøres før den er kjent.
    if (!statusKjent) return;
    if (!tilstand.ki_info_vist) {
      // Første generering i økten: informasjonen først, ingen kall ennå (FR-11).
      if (visKiInfo) kiInfo.current?.focus();
      setVisKiInfo(true);
      return;
    }
    generer();
  };

  const bekreftKiInfo = () => {
    send({ type: "ki_info_bekreftet" });
    setVisKiInfo(false);
    generer();
  };

  // Et lagret svar skjules under kjøring og mens en feil vises, så det ikke ser nytt ut.
  const svar = kjorer || feil ? null : tilstand.trinn2;

  return (
    <>
      <h1 className="mt-2 mb-2 text-display-mobil @bred:text-display">Forbedre CV og brev</h1>
      <p lang={lang} className="m-0 text-lead text-ink-muted [overflow-wrap:anywhere]">
        {resultat.stillingstittel}
      </p>

      <SkrivemodusVelger
        valgt={skrivemodus}
        vedValg={setSkrivemodus}
        vedLagForslag={lagForslag}
        kjorer={kjorer}
        laster={!statusKjent}
      />

      {visKiInfo && !tilstand.ki_info_vist && (
        <KiInfoKort
          ref={kiInfo}
          modell={modellNavn(status?.modell ?? STANDARD_MODELL)}
          demomodus={demomodus}
          vedBekreft={bekreftKiInfo}
        />
      )}

      {kjorer && (
        <div className="mt-4">
          <FremdriftKort demomodus={demomodus} fremdrift={FORBEDRE_FREMDRIFT} />
        </div>
      )}

      {!kjorer && feil && (
        <div ref={feilKort} tabIndex={-1} className="mt-4">
          <FeilKort melding={meldingFor(feil[0])} vedHandling={() => void provIgjen().then(ferdig)} />
        </div>
      )}

      {svar && svar.skrivemodus === "foresla" && (
        <ForeslaResultat svar={svar} resultat={resultat} overskrift={forsteResultat} />
      )}

      <p className="m-0 mt-7">
        <Link
          href={RESULTAT_STI}
          className="inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-center text-button text-accent no-underline"
        >
          Tilbake til resultatet
        </Link>
      </p>
    </>
  );
}

function ForeslaResultat({
  svar,
  resultat,
  overskrift,
}: {
  svar: ForbedreSvar;
  resultat: AnalyseResultat;
  overskrift: RefObject<HTMLHeadingElement | null>;
}) {
  // Teksten fra trinn 2 er på CV-ens språk (`svar.sprak`); nøkkelordene på annonsens.
  const lang = svar.sprak === "en" ? "en" : undefined;
  const etterIndeks = new Map(resultat.nokkelord.map((ord) => [ord.indeks, ord]));
  const forslag = svar.forslag.flatMap((f) => {
    const ord = etterIndeks.get(f.nokkelord_indeks);
    return ord ? [{ forslag: f, ord }] : [];
  });
  const sporsmal = svar.sporsmal.flatMap((s) => {
    const ord = etterIndeks.get(s.nokkelord_indeks);
    return ord ? [ord] : [];
  });

  return (
    <div>
      <section aria-labelledby="forslag-tittel" className={KORT}>
        <div className="flex flex-wrap items-center gap-3">
          <h2 ref={overskrift} tabIndex={-1} id="forslag-tittel" className="m-0 text-group-title text-ink">
            Forslag til CV-en
          </h2>
          <KiPille />
        </div>
        {forslag.length > 0 ? (
          <ul className="m-0 mt-3 grid list-none grid-cols-1 gap-3 p-0 @bred:grid-cols-2">
            {forslag.map(({ forslag: f, ord }, i) => (
              <ForslagKort key={`${i}-${f.nokkelord_indeks}`} forslag={f} nokkelord={ord} lang={lang} />
            ))}
          </ul>
        ) : (
          <p className="m-0 mt-2 text-ink-muted">Vi har ingen forslag til CV-en denne gangen.</p>
        )}
      </section>

      {sporsmal.length > 0 && (
        <section aria-labelledby="sporsmal-tittel" className={KORT}>
          <div className="flex flex-wrap items-center gap-3">
            <h2 id="sporsmal-tittel" className="m-0 text-group-title text-ink">
              Spørsmål om det som mangler
            </h2>
            <KodePille />
          </div>
          <ul className="m-0 mt-3 grid list-none grid-cols-1 gap-3 p-0 @bred:grid-cols-2">
            {sporsmal.map((ord) => (
              <SporsmalKort key={ord.indeks} nokkelord={ord} sprak={svar.sprak} />
            ))}
          </ul>
        </section>
      )}

      {svar.brevdisposisjon && <Brevdisposisjon disposisjon={svar.brevdisposisjon} lang={lang} />}
    </div>
  );
}
