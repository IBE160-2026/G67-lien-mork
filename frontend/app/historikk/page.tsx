"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { FeilKort } from "@/components/FeilKort";
import { GapSomGarIgjen, type GapTilstand } from "@/components/GapSomGarIgjen";
import { HistorikkRad, type RadHandling } from "@/components/HistorikkRad";
import { TilstandsKort } from "@/components/TilstandsKort";
import { useAnalyse } from "@/lib/AnalyseKontekst";
import { hentAnalyser, hentGap, hentLagretAnalyse, hentLagretCv, type AnalyseOversiktUt } from "@/lib/api";
import { useKonto } from "@/lib/KontoKontekst";
import { loggInnSti } from "@/lib/konto";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { hentStatus } from "@/lib/status";
import { HISTORIKK_STI } from "@/lib/stier";

const OVERSKRIFT_KLASSER = "mt-2 mb-2 text-display-mobil @bred:text-display";

const TOM_HISTORIKK = "Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»";

type Liste =
  | { tilstand: "laster" }
  | { tilstand: "feil"; feil: Feil }
  | { tilstand: "klar"; analyser: AnalyseOversiktUt[] };

interface RadTilstand {
  id: string;
  pagar: RadHandling | null;
  feil: Feil | null;
}

const erIkkeInnlogget = (feil: Feil[]) => feil.some((f) => f.kode === "IKKE_INNLOGGET");

/** Første feil, eller `INTERN_FEIL` når listen er tom. */
const forsteFeil = (feil: Feil[]): Feil => feil[0] ?? { kode: "INTERN_FEIL", felt: null, detaljer: null };

/**
 * Historikk (FR-20, FR-21; EXPERIENCE.md, Historikk, Historikkrad og Tilbakevendende gap). Bare for innloggede: utlogget
 * sendes studenten til Logg inn med `?neste=/historikk`.
 *
 * «Åpne» henter øyeblikksbildet og legger det i en ny økt uendret (`nullstill`, så
 * `analyse_fullfort` med resultatet, som har CV-en og annonsen, eventuelt `trinn2_fullfort`,
 * og `lagret` med id-ene, så en ny «Lagre» skriver over samme rad med `PUT`), og viser
 * Resultat. Ingenting regnes på nytt. Bare om KI-informasjonen er bekreftet, tas med.
 *
 * «Analyser lagret CV mot ny annonse» henter CV-teksten, legger den i økten med tom annonse
 * og viser Analyse med CV-en utfylt. Trinn 1 får bare teksten, aldri `lagret_cv_id`; id-en
 * huskes i økten bare for neste lagring. I demomodus kan bare testparene analyseres, så da
 * går handlingen rett til Analyse, som viser testparene og «I demomodus kan du bare analysere
 * testparene» (valgt løsning i story 4.4); økten røres ikke.
 *
 * Under listen står «Gap som går igjen» fra `GET /api/gap`, hentet etter at listen er lastet
 * og bare med minst to analyser, med eget «Prøv igjen» ved feil.
 */
export default function Historikk() {
  const router = useRouter();
  const { konto, lastet, settKonto } = useKonto();
  const { tilstand, send } = useAnalyse();
  const [liste, setListe] = useState<Liste>({ tilstand: "laster" });
  const [forsok, setForsok] = useState(0);
  const [rad, setRad] = useState<RadTilstand | null>(null);
  const [gap, setGap] = useState<GapTilstand>({ tilstand: "laster" });
  const [gapForsok, setGapForsok] = useState(0);
  // Modusen fra `GET /api/status`; ukjent (feil) regnes som normal modus.
  const demomodus = useRef<Promise<boolean>>(Promise.resolve(false));
  const overskrift = useRef<HTMLHeadingElement>(null);
  const avbryt = useRef<AbortController | null>(null);

  const epost = konto?.epost ?? null;

  // Ny konto innlogget: listen og raden hører til den forrige; begynn på nytt.
  const [listeFor, setListeFor] = useState(epost);
  if (listeFor !== epost) {
    setListeFor(epost);
    setListe({ tilstand: "laster" });
    setRad(null);
    setGap({ tilstand: "laster" });
  }

  // Utlogget: til Logg inn og tilbake hit etterpå.
  useEffect(() => {
    if (lastet && !konto) router.replace(loggInnSti(HISTORIKK_STI));
  }, [lastet, konto, router]);

  useEffect(() => () => avbryt.current?.abort(), []);

  useEffect(() => {
    const kontroll = new AbortController();
    demomodus.current = hentStatus(kontroll.signal).then((status) => status?.demomodus ?? false);
    return () => kontroll.abort();
  }, []);

  const utlogget = useCallback(() => {
    settKonto(null);
  }, [settKonto]);

  useEffect(() => {
    if (!epost) return;
    const kontroll = new AbortController();
    void hentAnalyser(kontroll.signal).then((svar) => {
      if (kontroll.signal.aborted) return;
      if (svar.ok) setListe({ tilstand: "klar", analyser: svar.data });
      else if (erIkkeInnlogget(svar.feil)) utlogget();
      else setListe({ tilstand: "feil", feil: forsteFeil(svar.feil) });
    });
    return () => kontroll.abort();
  }, [epost, forsok, utlogget]);

  // Gapene hentes først når listen er lastet og har minst to analyser; med færre vises bare
  // forklaringen. Slik går det heller aldri to kall samtidig som begge kan logge ut.
  const kanHenteGap = liste.tilstand === "klar" && liste.analyser.length >= 2;

  useEffect(() => {
    if (!kanHenteGap) return;
    const kontroll = new AbortController();
    void hentGap(kontroll.signal).then((svar) => {
      if (kontroll.signal.aborted) return;
      if (svar.ok) setGap({ tilstand: "klar", gap: svar.data.gap });
      else if (erIkkeInnlogget(svar.feil)) utlogget();
      else setGap({ tilstand: "feil", feil: forsteFeil(svar.feil) });
    });
    return () => kontroll.abort();
  }, [kanHenteGap, gapForsok, utlogget]);

  async function handling(analyse: AnalyseOversiktUt, type: RadHandling) {
    if (rad?.pagar || !epost) return;
    setRad({ id: analyse.id, pagar: type, feil: null });
    const kontroll = new AbortController();
    avbryt.current = kontroll;
    if (type === "gjenbruk" && (await demomodus.current)) {
      if (kontroll.signal.aborted) return;
      router.push("/");
      return;
    }

    const feilet = (feil: Feil[]) => {
      if (erIkkeInnlogget(feil)) utlogget();
      else setRad({ id: analyse.id, pagar: null, feil: forsteFeil(feil) });
    };

    if (type === "apne") {
      const bilde = await hentLagretAnalyse(analyse.id, kontroll.signal);
      if (kontroll.signal.aborted) return;
      if (!bilde.ok) return feilet(bilde.feil);
      const { resultat, trinn2, id, lagret_cv_id } = bilde.data;
      const kiInfoVist = tilstand.ki_info_vist;
      // En ny økt: ingenting fra en annen analyse (forrige resultat, grense i trinn 2) følger med.
      send({ type: "nullstill" });
      if (kiInfoVist) send({ type: "ki_info_bekreftet" });
      // Øyeblikksbildet slik det ble lagret; `analyse_fullfort` tømmer trinn 2, så det kommer etter.
      send({ type: "analyse_fullfort", resultat });
      if (trinn2) send({ type: "trinn2_fullfort", trinn2 });
      send({ type: "lagret", analyse_id: id, lagret_cv_id, konto: epost });
      router.push("/resultat");
      return;
    }

    const cv = await hentLagretCv(analyse.lagret_cv_id, kontroll.signal);
    if (kontroll.signal.aborted) return;
    if (!cv.ok) return feilet(cv.feil);
    const kiVist = tilstand.ki_info_vist;
    // Ingen gammel analyse fra en annen annonse skal henge igjen i økten.
    send({ type: "nullstill" });
    if (kiVist) send({ type: "ki_info_bekreftet" });
    send({ type: "cv_endret", cv: cv.data.cv, lagret_cv: { id: cv.data.id, konto: epost } });
    send({ type: "annonse_endret", annonse: "" });
    router.push("/");
  }

  const visListe = lastet && konto;

  return (
    <>
      <h1 ref={overskrift} tabIndex={-1} className={OVERSKRIFT_KLASSER}>
        Historikk
      </h1>
      {!visListe && <p className="m-0 text-ink-muted">Laster …</p>}
      {visListe && liste.tilstand === "laster" && <p className="m-0 text-ink-muted">Henter analysene…</p>}
      {visListe && liste.tilstand === "feil" && (
        <FeilKort
          melding={meldingFor(liste.feil)}
          vedHandling={() => {
            overskrift.current?.focus();
            setListe({ tilstand: "laster" });
            setGap({ tilstand: "laster" });
            setForsok((n) => n + 1);
          }}
        />
      )}
      {visListe && liste.tilstand === "klar" && liste.analyser.length === 0 && (
        <div className="mt-5">
          <TilstandsKort>
            <p className="m-0 font-semibold">{TOM_HISTORIKK}</p>
            <Link
              href="/"
              className="mt-3 inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent no-underline"
            >
              Gå til Analyse
            </Link>
          </TilstandsKort>
        </div>
      )}
      {visListe && liste.tilstand === "klar" && liste.analyser.length > 0 && (
        <section aria-labelledby="lagrede-tittel" className="mt-5">
          <h2 id="lagrede-tittel" className="m-0 text-group-title text-ink">
            Lagrede analyser
          </h2>
          <ul aria-labelledby="lagrede-tittel" className="m-0 mt-3 flex list-none flex-col gap-3 p-0">
            {liste.analyser.map((analyse) => (
              <HistorikkRad
                key={analyse.id}
                analyse={analyse}
                pagar={rad?.id === analyse.id ? rad.pagar : null}
                feil={rad?.id === analyse.id ? rad.feil : null}
                vedHandling={(type) => void handling(analyse, type)}
              />
            ))}
          </ul>
        </section>
      )}
      {visListe && liste.tilstand === "klar" && (
        <GapSomGarIgjen
          antallAnalyser={liste.analyser.length}
          gap={gap}
          vedProvIgjen={() => {
            setGap({ tilstand: "laster" });
            setGapForsok((n) => n + 1);
          }}
        />
      )}
    </>
  );
}
