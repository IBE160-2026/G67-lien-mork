"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type RefObject } from "react";
import { Brevdisposisjon } from "@/components/Brevdisposisjon";
import { Brevutkast } from "@/components/Brevutkast";
import { FeilKort } from "@/components/FeilKort";
import { FoerEtterKort } from "@/components/FoerEtterKort";
import { ForslagKort } from "@/components/ForslagKort";
import { ANALYSE_FREMDRIFT, FORBEDRE_FREMDRIFT, FremdriftKort } from "@/components/FremdriftKort";
import { KiInfoKort } from "@/components/KiInfoKort";
import { KiPille } from "@/components/KiPille";
import { KodePille } from "@/components/KodePille";
import { LagreKnapp } from "@/components/LagreKnapp";
import { SKRIVEMODUSER, SkrivemodusVelger } from "@/components/SkrivemodusVelger";
import { SporsmalKort } from "@/components/SporsmalKort";
import { TilstandsKort } from "@/components/TilstandsKort";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import {
  hentTestpar,
  type AnalyseResultat,
  type ForbedreForesporsel,
  type ForbedreSvar,
  type NokkelordResultat,
  type Skrivemodus,
} from "@/lib/api";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { hentStatus, modellNavn, type Status } from "@/lib/status";
import { FORBEDRE_STI } from "@/lib/stier";
import { useAnalyseKjoring } from "@/lib/useAnalyseKjoring";
import { useForbedreKjoring } from "@/lib/useForbedreKjoring";

const KORT = "mt-4 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6";

/** Brukes til KI-informasjonen før `GET /api/status` har svart. */
const STANDARD_MODELL = "claude-haiku-5-5";

const RESULTAT_STI = "/resultat";

const VENT_PA_FORSLAG = "Du kan lagre når forslagene er ferdige.";

const DEMOLAS_TEKST =
  "I demomodus finnes forslag bare for testparenes opprinnelige CV. Analyser den opprinnelige CV-en for å prøve Forbedre.";
const BRUK_OPPRINNELIG_CV = "Bruk opprinnelig CV";
const BYTTES_UT = "Den endrede CV-en byttes ut med testparets opprinnelige CV.";
const TESTPAR_IKKE_FUNNET = "Fant ikke testparet for denne annonsen. Velg et testpar på nytt.";
const FORTSATT_LAST =
  "Den opprinnelige CV-en ga heller ikke forslag i demomodus. Velg et testpar på nytt.";

const MODUSNAVN = Object.fromEntries(SKRIVEMODUSER.map((m) => [m.verdi, m.navn])) as Record<
  Skrivemodus,
  string
>;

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
 * Forbedre (trinn 2; EXPERIENCE.md, UJ-3; key-forbedre-mockupen). Uten resultat i økten
 * sendes brukeren stille tilbake til Analyse. Når trinn 2 ikke kan svare for analysen
 * (`trinn2_tilgjengelig` er false; bare i demomodus for en endret CV, FR-26), vises
 * demolåsen (bare når `GET /api/status` sier demomodus; ellers et feilkort). Låsen
 * avgjøres bare av `trinn2_tilgjengelig`; frontend sammenligner aldri CV-er (AD-7).
 */
export default function Forbedre() {
  const { tilstand } = useAnalyse();
  const router = useRouter();
  const resultat = tilstand.resultat;
  const tilgjengelig = resultat?.trinn2_tilgjengelig ?? false;
  const overskrift = useRef<HTMLHeadingElement>(null);
  const varLast = useRef(!tilgjengelig);
  // `undefined` til `GET /api/status` har svart; `null` når kallet feilet (normal modus-tekst).
  const [status, setStatus] = useState<Status | null | undefined>(undefined);
  // Om trinn 2 lager forslag nå; «Lagre» venter til svaret er i økten.
  const [genererer, setGenererer] = useState(false);

  useEffect(() => {
    if (!resultat) router.replace("/");
  }, [resultat, router]);

  useEffect(() => {
    const avbryt = new AbortController();
    hentStatus(avbryt.signal).then((svar) => {
      if (!avbryt.signal.aborted) setStatus(svar);
    });
    return () => avbryt.abort();
  }, []);

  useEffect(() => {
    // Fra låst til åpen på samme side («Bruk opprinnelig CV»): fokus til overskriften.
    if (varLast.current && tilgjengelig) overskrift.current?.focus();
    varLast.current = !tilgjengelig;
  }, [tilgjengelig]);

  if (!resultat) return null;

  const lang = resultat.sprak === "en" ? "en" : undefined;
  // Utenfor demomodus skal trinn 2 alltid være tilgjengelig; ellers er noe feil hos oss.
  const feilUtenforDemo = !tilgjengelig && status !== undefined && !status?.demomodus;

  return (
    <>
      <h1 ref={overskrift} tabIndex={-1} className="mt-2 mb-2 text-display-mobil @bred:text-display">
        Forbedre CV og brev
      </h1>
      <p lang={lang} className="m-0 text-lead text-ink-muted [overflow-wrap:anywhere]">
        {resultat.stillingstittel}
      </p>

      {tilgjengelig ? (
        <Trinn2 resultat={resultat} status={status} vedKjoring={setGenererer} />
      ) : feilUtenforDemo ? (
        <div className="mt-5">
          <FeilKort
            melding={meldingFor({ kode: "INTERN_FEIL", felt: null, detaljer: null })}
            handling="Tilbake til resultatet"
            lenke={RESULTAT_STI}
          />
        </div>
      ) : status?.demomodus ? (
        <DemoLas resultat={resultat} />
      ) : null}

      {!feilUtenforDemo && (
        <LagreKnapp
          className="mt-7"
          opptatt={genererer ? VENT_PA_FORSLAG : null}
        >
          {/* Lagre (FR-19): analysen og trinn 2-svaret i økten, om det finnes. */}
          <Link
            href={RESULTAT_STI}
            className="inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-center text-button text-accent no-underline"
          >
            Tilbake til resultatet
          </Link>
        </LagreKnapp>
      )}
    </>
  );
}

/**
 * Demolåsen (EXPERIENCE.md, State Patterns: Demomodus; FR-26): forklaringen og
 * «Bruk opprinnelig CV». Knappen henter testparene og velger paret med nøyaktig samme
 * stillingsannonse som økten (et likhetsoppslag på annonsen, aldri en sammenligning av
 * CV-er), analyserer parets opprinnelige CV på nytt og går til Forbedre.
 */
function DemoLas({ resultat }: { resultat: AnalyseResultat }) {
  const { kjorer, feil, start, provIgjen } = useAnalyseKjoring();
  const [henter, setHenter] = useState(false);
  const [hentFeil, setHentFeil] = useState<Feil[] | null>(null);
  // Tekst for en stopp som et nytt forsøk ikke kan løse (vises med lenke til testparene).
  const [stopp, setStopp] = useState<string | null>(null);
  const forsokt = useRef(false);
  const avmontering = useRef<AbortController | null>(null);
  const feilKort = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const kontroller = new AbortController();
    avmontering.current = kontroller;
    return () => kontroller.abort();
  }, []);

  const opptatt = henter || kjorer;
  const visFeil = !opptatt ? (hentFeil ?? feil) : null;

  useEffect(() => {
    // Ny analyse ferdig, men fortsatt låst: si det i stedet for å bli stående stille.
    if (forsokt.current) setStopp(FORTSATT_LAST);
  }, [resultat]);

  useEffect(() => {
    if (visFeil || stopp) feilKort.current?.focus();
  }, [visFeil, stopp]);

  const brukOpprinnelig = async () => {
    const signal = avmontering.current?.signal;
    if (opptatt || !signal || signal.aborted) return;
    setHentFeil(null);
    setStopp(null);
    setHenter(true);
    // Ett forsøk: studenten kan prøve igjen fra feilkortet (de ti forsøkene er for oppstart).
    const svar = await hentTestpar(signal, { forsok: 1 });
    if (signal.aborted) return;
    setHenter(false);
    if (!svar.ok) {
      setHentFeil(svar.feil);
      return;
    }
    const par = svar.data.find((p) => p.annonse === resultat.annonse);
    if (!par) {
      // Et nytt forsøk kan ikke lykkes; studenten må velge testpar på nytt.
      setStopp(TESTPAR_IKKE_FUNNET);
      return;
    }
    forsokt.current = true;
    await start({ cv: par.cv, annonse: par.annonse }, { til: FORBEDRE_STI });
  };

  return (
    <div className="mt-5">
      <TilstandsKort>
        <p id="demolas-tekst" className="m-0">
          {DEMOLAS_TEKST}
        </p>
        <p id="demolas-bytte" className="m-0 mt-2 text-note text-ink-muted">
          {BYTTES_UT}
        </p>
        <button
          type="button"
          aria-disabled={opptatt || undefined}
          aria-describedby="demolas-tekst demolas-bytte"
          onClick={() => void brukOpprinnelig()}
          className="mt-4 inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
        >
          {opptatt ? "Analyserer…" : BRUK_OPPRINNELIG_CV}
        </button>
      </TilstandsKort>

      {kjorer && (
        <div className="mt-4">
          <FremdriftKort demomodus fremdrift={ANALYSE_FREMDRIFT} />
        </div>
      )}

      {!opptatt && stopp && (
        <div ref={feilKort} tabIndex={-1} className="mt-4">
          <FeilKort melding={stopp} handling="Velg testpar" lenke="/" />
        </div>
      )}

      {!stopp && visFeil && (
        <div ref={feilKort} tabIndex={-1} className="mt-4">
          <FeilKort
            melding={meldingFor(visFeil[0])}
            // Feilet hentingen av testparene, hentes de på nytt; feilet analysen, prøves den igjen.
            vedHandling={() => (hentFeil ? void brukOpprinnelig() : provIgjen())}
          />
        </div>
      )}
    </div>
  );
}

/**
 * Trinn 2 for en analyse der `generer` kan svare. Studenten velger skrivemodus og lager
 * forslag. Før første generering i økten vises KI-informasjonen (FR-11). Svaret vises
 * først når API-et har svart, altså etter sitatkontrollen (FR-15), og lagres i økten med
 * `trinn2_fullfort`. Svarer tjeneren `GRENSE_TRINN2`, lagres det i økten
 * (`trinn2_grense_nadd`), og «Lag forslag» er avslått med meldingen til CV-en eller
 * annonsen endres; ingen telling i klienten.
 */
function Trinn2({
  resultat,
  status,
  vedKjoring,
}: {
  resultat: AnalyseResultat;
  status: Status | null | undefined;
  /** Sier fra når en generering starter og slutter (for «Lagre»). */
  vedKjoring: (kjorer: boolean) => void;
}) {
  const { tilstand, send } = useAnalyse();
  const [skrivemodus, setSkrivemodus] = useState<Skrivemodus>("foresla");
  const [visKiInfo, setVisKiInfo] = useState(false);
  const { kjorer, feil, start, provIgjen } = useForbedreKjoring();
  const kiInfo = useRef<HTMLElement>(null);
  const forsteResultat = useRef<HTMLHeadingElement>(null);
  const feilKort = useRef<HTMLDivElement>(null);
  const grenseKort = useRef<HTMLDivElement>(null);
  const grenseFeil = feil?.find((f) => f.kode === "GRENSE_TRINN2") ?? null;
  const grense = tilstand.trinn2_grense || grenseFeil !== null;

  const varGrense = useRef(grense);

  useEffect(() => {
    vedKjoring(kjorer);
  }, [kjorer, vedKjoring]);

  // Forlates trinn 2 (f.eks. demolåsen), går ingen generering lenger.
  useEffect(() => () => vedKjoring(false), [vedKjoring]);

  useEffect(() => {
    if (grenseFeil) send({ type: "trinn2_grense_nadd" });
  }, [grenseFeil, send]);

  useEffect(() => {
    // Grensen nås nå (ikke allerede fra økten): fokus til meldingen over den avslåtte
    // knappen, etter at den er montert.
    if (grense && !varGrense.current) grenseKort.current?.focus();
    varGrense.current = grense;
  }, [grense]);

  useEffect(() => {
    if (visKiInfo) kiInfo.current?.focus();
  }, [visKiInfo]);

  const demomodus = status?.demomodus ?? false;

  const statusKjent = status !== undefined;

  // Fokus etter en generering flyttes i en effekt, altså etter at React har satt inn det nye
  // svaret. Med `requestAnimationFrame` kunne fokus havne på overskriften i det forrige
  // svaret (f.eks. «Forslag til CV-en»), som så ble fjernet.
  const ventendeFokus = useRef<"resultat" | "feil" | null>(null);
  const [fokusTeller, setFokusTeller] = useState(0);

  useEffect(() => {
    const mal = ventendeFokus.current;
    if (!mal) return;
    ventendeFokus.current = null;
    (mal === "resultat" ? forsteResultat : feilKort).current?.focus();
  }, [fokusTeller]);

  const ferdig = (ok: boolean) => {
    // Svaret er i økten: fokus til første resultatoverskrift; ved feil til feilkortet
    // (EXPERIENCE.md, Fokus). Grensen fokuseres i sin egen effekt.
    ventendeFokus.current = ok ? "resultat" : "feil";
    setFokusTeller((n) => n + 1);
  };

  const generer = () => {
    void start(foresporsel(resultat, skrivemodus)).then(ferdig);
  };

  const lagForslag = () => {
    // KI-informasjonen avhenger av modusen; ingenting kjøres før den er kjent.
    if (!statusKjent || grense) return;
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
    if (!grense) generer();
  };

  // Det forrige svaret står til det nye er kontrollert og lagret i økten, også om studenten
  // bytter skrivemodus før neste generering. Mens en feil vises, skjules det, så det ikke
  // ser nytt ut.
  // Grensen er ingen feil med svaret som vises: det forrige svaret blir stående.
  const visFeil = feil && !grenseFeil ? feil : null;
  const svar = visFeil ? null : tilstand.trinn2;

  return (
    <>
      <SkrivemodusVelger
        valgt={skrivemodus}
        vedValg={setSkrivemodus}
        vedLagForslag={lagForslag}
        kjorer={kjorer}
        laster={!statusKjent}
        grense={grense ? meldingFor({ kode: "GRENSE_TRINN2", felt: null, detaljer: null }) : null}
        grenseRef={grenseKort}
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

      {!kjorer && visFeil && (
        <div ref={feilKort} tabIndex={-1} className="mt-4">
          <FeilKort melding={meldingFor(visFeil[0])} vedHandling={() => void provIgjen().then(ferdig)} />
        </div>
      )}

      {svar && (
        <div aria-busy={kjorer || undefined}>
          {kjorer ? (
            <p className="m-0 mt-4 text-note text-ink-muted">Viser forrige svar mens det nye lages.</p>
          ) : (
            svar.skrivemodus !== skrivemodus && (
              <p className="m-0 mt-4 text-note text-ink-muted">
                Dette er svaret for {MODUSNAVN[svar.skrivemodus]}. Trykk «Lag forslag» for å lage det
                andre.
              </p>
            )
          )}
          <Trinn2Resultat svar={svar} resultat={resultat} overskrift={forsteResultat} />
        </div>
      )}
    </>
  );
}

function Trinn2Resultat({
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
  const sporsmal = svar.sporsmal.flatMap((s) => {
    const ord = etterIndeks.get(s.nokkelord_indeks);
    return ord ? [ord] : [];
  });

  return (
    <div>
      {svar.skrivemodus === "foresla" ? (
        <ForslagSeksjon svar={svar} etterIndeks={etterIndeks} lang={lang} overskrift={overskrift} />
      ) : (
        <OmskrivingSeksjon svar={svar} etterIndeks={etterIndeks} lang={lang} overskrift={overskrift} />
      )}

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

      {svar.skrivemodus === "foresla" && svar.brevdisposisjon && (
        <Brevdisposisjon disposisjon={svar.brevdisposisjon} lang={lang} />
      )}
      {svar.skrivemodus === "skriv_om" && svar.brevutkast && (
        <Brevutkast utkast={svar.brevutkast} lang={lang} />
      )}
    </div>
  );
}

interface SeksjonProps {
  svar: ForbedreSvar;
  etterIndeks: Map<number, NokkelordResultat>;
  lang?: string;
  overskrift: RefObject<HTMLHeadingElement | null>;
}

function ForslagSeksjon({ svar, etterIndeks, lang, overskrift }: SeksjonProps) {
  const forslag = svar.forslag.flatMap((f) => {
    const ord = etterIndeks.get(f.nokkelord_indeks);
    return ord ? [{ forslag: f, ord }] : [];
  });
  return (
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
  );
}

function OmskrivingSeksjon({ svar, etterIndeks, lang, overskrift }: SeksjonProps) {
  const omskrivinger = svar.omskrivinger.flatMap((o) => {
    const ord = etterIndeks.get(o.nokkelord_indeks);
    return ord ? [{ omskriving: o, ord }] : [];
  });
  return (
    <section aria-labelledby="omskrivinger-tittel" className={KORT}>
      <div className="flex flex-wrap items-center gap-3">
        <h2 ref={overskrift} tabIndex={-1} id="omskrivinger-tittel" className="m-0 text-group-title text-ink">
          Omskrevne tekster
        </h2>
        <KiPille />
      </div>
      {omskrivinger.length > 0 ? (
        <ul className="m-0 list-none p-0">
          {omskrivinger.map(({ omskriving, ord }, i) => (
            <FoerEtterKort
              key={`${i}-${omskriving.nokkelord_indeks}`}
              omskriving={omskriving}
              nokkelord={ord}
              lang={lang}
            />
          ))}
        </ul>
      ) : (
        <p className="m-0 mt-2 text-ink-muted">Vi har ingen omskrevne tekster denne gangen.</p>
      )}
    </section>
  );
}
