"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { BekreftDialog } from "@/components/BekreftDialog";
import { FeilKort } from "@/components/FeilKort";
import { lokalDato } from "@/components/HistorikkRad";
import { TilstandsKort } from "@/components/TilstandsKort";
import { lagringForKonto, useAnalyse } from "@/lib/AnalyseKontekst";
import { hentMineData, slettAnalyse, slettCv, slettKonto, type MineDataUt } from "@/lib/api";
import { useKonto } from "@/lib/KontoKontekst";
import { loggInnSti } from "@/lib/konto";
import { meldingFor, type Feil } from "@/lib/meldinger";
import {
  BEKREFT_CV,
  BEKREFT_KONTO,
  TOM_ANALYSER,
  TOM_CVER,
  antallTekst,
  bekreftAnalyseTekst,
} from "@/lib/mineData";
import { MINE_DATA_STI } from "@/lib/stier";

const OVERSKRIFT_KLASSER = "mt-2 mb-2 text-display-mobil @bred:text-display";
const SEKSJON_TITTEL = "m-0 text-group-title text-ink";
const KORT = "rounded-xl border-2 border-line bg-surface p-4 @bred:rounded-card @bred:p-5";
const SLETT_KNAPP =
  "inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent";

type Data =
  | { tilstand: "laster" }
  | { tilstand: "feil"; feil: Feil }
  | { tilstand: "klar"; data: MineDataUt };

type Sletting =
  | { type: "analyse"; id: string; navn: string }
  | { type: "cv"; id: string }
  | { type: "konto" };

/** Seksjonen fokus går til når elementet utløseren hørte til, er slettet. */
type Seksjon = "cver" | "analyser" | "konto";

const SEKSJON: Record<Sletting["type"], Seksjon> = { analyse: "analyser", cv: "cver", konto: "konto" };

const erIkkeInnlogget = (feil: Feil[]) => feil.some((f) => f.kode === "IKKE_INNLOGGET");
const forsteFeil = (feil: Feil[]): Feil => feil[0] ?? { kode: "INTERN_FEIL", felt: null, detaljer: null };

/**
 * Mine data (FR-22, FR-23; EXPERIENCE.md, Mine data og Bekreftelsesdialog). Bare for
 * innloggede: utlogget sendes studenten til Logg inn med `?neste=/mine-data`.
 *
 * Viser alt som er lagret fra `GET /api/mine-data` i tre seksjoner: «Lagrede CV-er» (dato og
 * de første 80 tegnene), «Lagrede analyser» (dato, navn og score) og «Konto» (e-post, når
 * samtykket ble gitt og når kontoen ble opprettet). Antallet er det samme som i databasen.
 *
 * Hver «Slett» åpner en modal bekreftelse med teksten fra EXPERIENCE.md. Etter sletting
 * hentes dataene på nytt og fokus går til seksjonens overskrift; ved «Avbryt» eller Esc går
 * fokus tilbake til knappen som åpnet dialogen. `IKKE_FUNNET` vises som «Fant ikke dette.» i
 * dialogen. Er analysen (eller CV-en) i økten slettet, glemmer økten `analyse_id`, så neste
 * «Lagre» lager en ny analyse. Etter at kontoen er slettet, er studenten utlogget og kommer
 * til Analyse.
 */
export default function MineData() {
  const router = useRouter();
  const { konto, lastet, settKonto } = useKonto();
  const { tilstand, send } = useAnalyse();
  const [data, setData] = useState<Data>({ tilstand: "laster" });
  const [forsok, setForsok] = useState(0);
  const [sletting, setSletting] = useState<Sletting | null>(null);
  const [sletter, setSletter] = useState(false);
  const [slettFeil, setSlettFeil] = useState<Feil | null>(null);
  const overskrift = useRef<HTMLHeadingElement>(null);
  const seksjoner = useRef<Record<Seksjon, HTMLHeadingElement | null>>({ cver: null, analyser: null, konto: null });
  const utloser = useRef<HTMLElement | null>(null);
  // Hvor fokus skal når dialogen er fjernet: utløseren (avbrutt) eller en seksjon (slettet).
  const fokusEtter = useRef<"utloser" | Seksjon | null>(null);
  const avbryt = useRef<AbortController | null>(null);
  // Satt når kontoen er slettet: da går vi til Analyse, ikke til Logg inn.
  const kontoSlettet = useRef(false);

  const epost = konto?.epost ?? null;

  // Ny konto innlogget: dataene hører til den forrige; begynn på nytt.
  const [dataFor, setDataFor] = useState(epost);
  if (dataFor !== epost) {
    setDataFor(epost);
    setData({ tilstand: "laster" });
    setSletting(null);
  }

  // Utlogget: til Logg inn og tilbake hit etterpå.
  useEffect(() => {
    if (lastet && !konto && !kontoSlettet.current) router.replace(loggInnSti(MINE_DATA_STI));
  }, [lastet, konto, router]);

  useEffect(() => () => avbryt.current?.abort(), []);

  const utlogget = useCallback(() => settKonto(null), [settKonto]);

  useEffect(() => {
    if (!epost) return;
    const kontroll = new AbortController();
    void hentMineData(kontroll.signal).then((svar) => {
      if (kontroll.signal.aborted) return;
      if (svar.ok) setData({ tilstand: "klar", data: svar.data });
      else if (erIkkeInnlogget(svar.feil)) utlogget();
      else setData({ tilstand: "feil", feil: forsteFeil(svar.feil) });
    });
    return () => kontroll.abort();
  }, [epost, forsok, utlogget]);

  // Fokus etter at dialogen er fjernet: mens den modale dialogen finnes, er resten av siden
  // inert og kan ikke få fokus (samme grunn som i `LagreKnapp`).
  useEffect(() => {
    if (sletting || !fokusEtter.current) return;
    const maal = fokusEtter.current;
    fokusEtter.current = null;
    if (maal === "utloser") {
      if (utloser.current?.isConnected) utloser.current.focus();
      else overskrift.current?.focus();
      return;
    }
    (seksjoner.current[maal] ?? overskrift.current)?.focus();
  }, [sletting]);

  function apne(ny: Sletting, knapp: HTMLElement) {
    if (sletting) return;
    utloser.current = knapp;
    setSlettFeil(null);
    setSletting(ny);
  }

  const lukk = useCallback(() => {
    fokusEtter.current = "utloser";
    setSlettFeil(null);
    setSletting(null);
  }, []);

  async function bekreft() {
    if (!sletting || sletter) return;
    setSletter(true);
    setSlettFeil(null);
    const kontroll = new AbortController();
    avbryt.current = kontroll;
    const svar =
      sletting.type === "analyse"
        ? await slettAnalyse(sletting.id, kontroll.signal)
        : sletting.type === "cv"
          ? await slettCv(sletting.id, kontroll.signal)
          : await slettKonto(kontroll.signal);
    if (kontroll.signal.aborted) return;
    setSletter(false);

    if (!svar.ok) {
      if (erIkkeInnlogget(svar.feil)) {
        setSletting(null);
        utlogget();
        return;
      }
      setSlettFeil(forsteFeil(svar.feil));
      // Slettingen kan ha gått gjennom selv om svaret feilet; vis det som faktisk er lagret.
      setForsok((n) => n + 1);
      return;
    }

    if (sletting.type === "konto") {
      kontoSlettet.current = true;
      setSletting(null);
      settKonto(null);
      // Erstatter Mine data i historikken, så «Tilbake» ikke fører til Logg inn.
      router.replace("/");
      return;
    }

    // Var den slettede analysen (eller CV-en den brukte) lagret i økten, glemmes `analyse_id`,
    // så neste «Lagre» lager en ny analyse i stedet for å skrive over en som ikke finnes.
    const okt = lagringForKonto(tilstand, epost);
    if (okt.analyse_id) {
      const analyser = data.tilstand === "klar" ? data.data.analyser : [];
      const oktAnalyse = analyser.find((a) => a.id === okt.analyse_id);
      const glemt =
        sletting.type === "analyse"
          ? okt.analyse_id === sletting.id
          : okt.lagret_cv_id === sletting.id || oktAnalyse?.lagret_cv_id === sletting.id;
      if (glemt) send({ type: "lagring_glemt" });
    }

    fokusEtter.current = SEKSJON[sletting.type];
    setSletting(null);
    setForsok((n) => n + 1);
  }

  const visData = lastet && konto;

  return (
    <>
      <h1 ref={overskrift} tabIndex={-1} className={OVERSKRIFT_KLASSER}>
        Mine data
      </h1>
      {!visData && <p className="m-0 text-ink-muted">Laster …</p>}
      {visData && data.tilstand === "laster" && <p className="m-0 text-ink-muted">Henter dataene dine…</p>}
      {visData && data.tilstand === "feil" && (
        <FeilKort
          melding={meldingFor(data.feil)}
          vedHandling={() => {
            overskrift.current?.focus();
            setData({ tilstand: "laster" });
            setForsok((n) => n + 1);
          }}
        />
      )}
      {visData && data.tilstand === "klar" && (
        <>
          <p className="m-0 text-ink-muted">Her ser du alt som er lagret om deg, og du kan slette det.</p>

          <section aria-labelledby="cver-tittel" className="mt-6">
            <h2
              id="cver-tittel"
              tabIndex={-1}
              ref={(el) => {
                seksjoner.current.cver = el;
              }}
              className={SEKSJON_TITTEL}
            >
              Lagrede CV-er
            </h2>
            <p className="m-0 mt-1 text-note text-ink-muted" data-testid="antall-cver">
              {antallTekst(data.data.cver.length, "CV", "CV-er")}
            </p>
            {data.data.cver.length === 0 ? (
              <div className="mt-3">
                <TomTilstand tekst={TOM_CVER} />
              </div>
            ) : (
              <ul aria-labelledby="cver-tittel" className="m-0 mt-3 flex list-none flex-col gap-3 p-0">
                {data.data.cver.map((cv) => {
                  const utdragId = `cv-${cv.id}-utdrag`;
                  return (
                    <li key={cv.id} className={KORT}>
                      <p className="m-0 text-note text-ink-muted">
                        Lagret <time dateTime={cv.opprettet}>{lokalDato(cv.opprettet)}</time>
                      </p>
                      <p
                        id={utdragId}
                        lang={cv.utdrag && cv.sprak === "en" ? "en" : undefined}
                        className="m-0 mt-1 text-ink [overflow-wrap:anywhere]"
                      >
                        {/* Tomt utdrag: CV-en kunne ikke dekrypteres (den kan likevel slettes). */}
                        {cv.utdrag || "Teksten kan ikke vises."}
                        {cv.utdrag.length >= 80 ? "…" : ""}
                      </p>
                      <button
                        type="button"
                        aria-haspopup="dialog"
                        aria-describedby={utdragId}
                        onClick={(e) => apne({ type: "cv", id: cv.id }, e.currentTarget)}
                        className={`mt-3 ${SLETT_KNAPP}`}
                      >
                        Slett
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          <section aria-labelledby="analyser-tittel" className="mt-7">
            <h2
              id="analyser-tittel"
              tabIndex={-1}
              ref={(el) => {
                seksjoner.current.analyser = el;
              }}
              className={SEKSJON_TITTEL}
            >
              Lagrede analyser
            </h2>
            <p className="m-0 mt-1 text-note text-ink-muted" data-testid="antall-analyser">
              {antallTekst(data.data.analyser.length, "analyse", "analyser")}
            </p>
            {data.data.analyser.length === 0 ? (
              <div className="mt-3">
                <TomTilstand tekst={TOM_ANALYSER} />
              </div>
            ) : (
              <ul aria-labelledby="analyser-tittel" className="m-0 mt-3 flex list-none flex-col gap-3 p-0">
                {data.data.analyser.map((analyse) => {
                  const navnId = `mine-analyse-${analyse.id}-navn`;
                  return (
                    <li key={analyse.id} className={KORT}>
                      <div className="flex items-start justify-between gap-4">
                        <div className="min-w-0">
                          <p className="m-0 text-note text-ink-muted">
                            <time dateTime={analyse.opprettet}>{lokalDato(analyse.opprettet)}</time>
                          </p>
                          <h3
                            id={navnId}
                            lang={analyse.sprak === "en" ? "en" : undefined}
                            className="m-0 mt-1 text-item-title text-ink [overflow-wrap:anywhere]"
                          >
                            {analyse.navn}
                          </h3>
                        </div>
                        <p className="m-0 flex shrink-0 flex-col items-end text-ink">
                          <span className="sr-only">Score {analyse.score} av 100</span>
                          <span aria-hidden="true" className="text-stat-number-mobil">
                            {analyse.score}
                          </span>
                          <span aria-hidden="true" className="text-note text-ink-muted">
                            av 100
                          </span>
                        </p>
                      </div>
                      <button
                        type="button"
                        aria-haspopup="dialog"
                        aria-describedby={navnId}
                        onClick={(e) =>
                          apne({ type: "analyse", id: analyse.id, navn: analyse.navn }, e.currentTarget)
                        }
                        className={`mt-3 ${SLETT_KNAPP}`}
                      >
                        Slett
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          <section aria-labelledby="konto-tittel" className="mt-7">
            <h2
              id="konto-tittel"
              tabIndex={-1}
              ref={(el) => {
                seksjoner.current.konto = el;
              }}
              className={SEKSJON_TITTEL}
            >
              Konto
            </h2>
            <div className={`mt-3 ${KORT}`}>
              <dl className="m-0 grid gap-x-4 gap-y-2 @bred:grid-cols-[max-content_1fr]">
                <dt className="text-note text-ink-muted">E-post</dt>
                <dd className="m-0 text-ink [overflow-wrap:anywhere]">{data.data.konto.epost}</dd>
                <dt className="text-note text-ink-muted">Samtykke gitt</dt>
                <dd className="m-0 text-ink">
                  <time dateTime={data.data.konto.samtykke_tid}>{lokalDato(data.data.konto.samtykke_tid)}</time>
                </dd>
                <dt className="text-note text-ink-muted">Konto opprettet</dt>
                <dd className="m-0 text-ink">
                  <time dateTime={data.data.konto.opprettet}>{lokalDato(data.data.konto.opprettet)}</time>
                </dd>
              </dl>
              <button
                type="button"
                aria-haspopup="dialog"
                onClick={(e) => apne({ type: "konto" }, e.currentTarget)}
                className={`mt-4 ${SLETT_KNAPP}`}
              >
                Slett konto
              </button>
            </div>
          </section>
        </>
      )}
      {sletting && (
        <BekreftDialog
          id="bekreft-sletting"
          tekst={
            sletting.type === "analyse"
              ? bekreftAnalyseTekst(sletting.navn)
              : sletting.type === "cv"
                ? BEKREFT_CV
                : BEKREFT_KONTO
          }
          bekreftEtikett={sletting.type === "konto" ? "Slett alt" : "Slett"}
          opptattEtikett="Sletter…"
          opptatt={sletter}
          feil={slettFeil ? meldingFor(slettFeil) : null}
          vedBekreft={() => void bekreft()}
          vedAvbryt={lukk}
        />
      )}
    </>
  );
}

function TomTilstand({ tekst }: { tekst: string }) {
  return (
    <TilstandsKort>
      <p className="m-0 font-semibold">{tekst}</p>
      <Link
        href="/"
        className="mt-3 inline-flex min-h-knapp items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent no-underline"
      >
        Gå til Analyse
      </Link>
    </TilstandsKort>
  );
}
