"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState, type FormEvent } from "react";
import { FeilKort } from "@/components/FeilKort";
import { LinjeFelt } from "@/components/LinjeFelt";
import { TilstandsKort } from "@/components/TilstandsKort";
import { useKonto, useLoggUt } from "@/lib/KontoKontekst";
import {
  KONTO_OPPRETTET,
  NESTE_PARAMETER,
  NY_KONTO_PARAMETER,
  loggInn,
  loggInnSti,
  registrerSti,
  tryggNeste,
} from "@/lib/konto";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { REGISTRER_STI } from "@/lib/stier";

const OVERSKRIFT_KLASSER = "mt-2 mb-2 text-display-mobil @bred:text-display";
const LENKE_KLASSER = "font-extrabold text-accent no-underline hover:underline focus-visible:underline";
const FEIL_ID = "logg-inn-feil";

const FEIL_INNLOGGING: Feil = {
  kode: "FEIL_INNLOGGING",
  felt: null,
  detaljer: null,
};

/**
 * Logg inn (FR-18; EXPERIENCE.md, Registrer / logg inn).
 *
 * Feil adresse eller passord gir alltid «Feil e-post eller passord.», også når et felt er
 * tomt (da sendes ingenting). Begge feltene merkes ugyldige og beskrives av meldingen, og
 * fokus går til e-postfeltet. Andre feil vises i feilkortet med «Prøv igjen». Etter
 * innlogging navigeres det på klienten til `?neste=` (bare en sti på samme nettsted) eller
 * til Analyse; ingen full sideinnlasting, så økten i `AnalyseKontekst` beholdes (AD-9).
 * E-post og passord ligger bare i komponentens tilstand.
 *
 * Er studenten allerede innlogget, vises «Du er logget inn som …» med «Logg ut» i stedet
 * for skjemaet.
 */
export default function LoggInn() {
  const router = useRouter();
  const { konto, settKonto } = useKonto();
  // Satt når innloggingen skjedde her: skjemaet står til navigeringen er ferdig.
  const [innloggetHer, setInnloggetHer] = useState(false);
  const [epost, setEpost] = useState("");
  const [passord, setPassord] = useState("");
  const [feil, setFeil] = useState<Feil | null>(null);
  const [sender, setSender] = useState(false);
  const senderRef = useRef(false);
  const avbryt = useRef<AbortController | null>(null);
  const [forsok, setForsok] = useState(0);
  const epostRef = useRef<HTMLInputElement>(null);
  const kortRef = useRef<HTMLDivElement>(null);

  const feilInnlogging = feil?.kode === "FEIL_INNLOGGING";

  // Ny feil: fokus til e-postfeltet ved feil innlogging, ellers til feilkortet.
  useEffect(() => {
    if (forsok === 0 || !feil) return;
    if (feilInnlogging) epostRef.current?.focus();
    else kortRef.current?.scrollIntoView({ block: "nearest" });
    // Bare en ny innsending skal flytte fokus.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [forsok]);

  // Avbryter et kall som fortsatt går når siden forlates.
  useEffect(() => () => avbryt.current?.abort(), []);

  async function loggInnNa() {
    if (senderRef.current) return;
    if (epost.trim() === "" || passord === "") {
      setFeil(FEIL_INNLOGGING);
      setForsok((n) => n + 1);
      return;
    }
    senderRef.current = true;
    setSender(true);
    setFeil(null);
    const kontroll = new AbortController();
    avbryt.current = kontroll;
    const svar = await loggInn({ epost, passord }, kontroll.signal);
    if (kontroll.signal.aborted) return;
    if (svar.ok) {
      setInnloggetHer(true);
      settKonto(svar.data);
      // Leses her og ikke med useSearchParams, så skjemaet kan tegnes på tjeneren.
      router.push(tryggNeste(new URLSearchParams(window.location.search).get(NESTE_PARAMETER)));
      return;
    }
    senderRef.current = false;
    setSender(false);
    setFeil(svar.feil.find((f) => f.kode === "FEIL_INNLOGGING") ?? svar.feil[0]);
    setForsok((n) => n + 1);
  }

  function vedInnsending(e: FormEvent) {
    e.preventDefault();
    void loggInnNa();
  }

  function vedEndring(sett: (verdi: string) => void) {
    return (verdi: string) => {
      sett(verdi);
      setFeil(null);
    };
  }

  return (
    <>
      <h1 className={OVERSKRIFT_KLASSER}>Logg inn</h1>
      <Suspense fallback={null}>
        <Bekreftelse />
      </Suspense>
      {konto && !innloggetHer ? (
        <Innlogget epost={konto.epost} />
      ) : (
        <form noValidate onSubmit={vedInnsending} className="mt-4 flex flex-col gap-4">
          <section className="flex flex-col gap-5 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6">
            <LinjeFelt
              ref={epostRef}
              id="epost"
              etikett="E-post"
              type="email"
              autoComplete="username"
              verdi={epost}
              skrivebeskyttet={sender}
              feilAndreSteder={feilInnlogging ? FEIL_ID : null}
              vedEndring={vedEndring(setEpost)}
            />
            <LinjeFelt
              id="passord"
              etikett="Passord"
              type="password"
              autoComplete="current-password"
              verdi={passord}
              skrivebeskyttet={sender}
              feilAndreSteder={feilInnlogging ? FEIL_ID : null}
              vedEndring={vedEndring(setPassord)}
            />
            {feilInnlogging && (
              // Settes inn på nytt ved hvert mislykket forsøk, så den leses opp hver gang.
              <p
                key={forsok}
                id={FEIL_ID}
                role="alert"
                className="-mt-2 mb-0 flex items-start gap-2 text-[0.875rem] font-extrabold text-gap"
              >
                <span aria-hidden="true">✕</span>
                <span>{meldingFor(FEIL_INNLOGGING)}</span>
              </p>
            )}
          </section>

          {feil && !feilInnlogging && (
            <div ref={kortRef}>
              <FeilKort
                id="logg-inn-tilstand"
                melding={meldingFor(feil)}
                vedHandling={() => void loggInnNa()}
              />
            </div>
          )}

          <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
            <button
              type="submit"
              aria-disabled={sender || undefined}
              className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
            >
              {sender ? "Logger inn…" : "Logg inn"}
            </button>
            <p className="m-0">
              Har du ikke konto?{" "}
              <Suspense
                fallback={
                  <Link href={REGISTRER_STI} className={LENKE_KLASSER}>
                    Opprett konto
                  </Link>
                }
              >
                <OpprettKontoLenke />
              </Suspense>
            </p>
          </div>
        </form>
      )}
    </>
  );
}

/** Allerede innlogget: hvem, og «Logg ut». Etter utlogging vises skjemaet igjen. */
function Innlogget({ epost }: { epost: string }) {
  const { loggUtNa, loggerUt, feil } = useLoggUt();
  return (
    <div className="mt-4 flex flex-col gap-4">
      <p className="m-0">
        Du er logget inn som <strong className="[overflow-wrap:anywhere]">{epost}</strong>.
      </p>
      {feil && <FeilKort melding={meldingFor(feil)} />}
      <div>
        <button
          type="button"
          aria-disabled={loggerUt || undefined}
          onClick={() => void loggUtNa()}
          className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent aria-disabled:cursor-default"
        >
          Logg ut
        </button>
      </div>
    </div>
  );
}

/** «Opprett konto», som tar `?neste=` med seg gjennom registreringen. */
function OpprettKontoLenke() {
  const neste = useSearchParams().get(NESTE_PARAMETER);
  return (
    <Link href={registrerSti(neste)} className={LENKE_KLASSER}>
      Opprett konto
    </Link>
  );
}

/**
 * Bekreftelsen etter registrering. Teksten settes etter første opptegning, i et
 * `role="status"`-område som finnes fra før, så den leses opp. Parameteret fjernes med
 * `router.replace` (`neste` beholdes), så bekreftelsen ikke kommer igjen ved ny innlasting;
 * teksten beholdes i komponentens tilstand.
 */
function Bekreftelse() {
  const parametre = useSearchParams();
  const ny = parametre.get(NY_KONTO_PARAMETER) === "1";
  const neste = parametre.get(NESTE_PARAMETER);
  const router = useRouter();
  const [vis, setVis] = useState(false);

  useEffect(() => {
    if (!ny) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- teksten skal komme etter første opptegning
    setVis(true);
    router.replace(loggInnSti(neste), { scroll: false });
  }, [ny, neste, router]);

  return (
    <div role="status" className={vis ? "mt-4" : undefined}>
      {vis && (
        <TilstandsKort variant="suksess">
          <p className="m-0 flex gap-2 font-extrabold">
            <span aria-hidden="true">✓</span>
            <span>{KONTO_OPPRETTET}</span>
          </p>
        </TilstandsKort>
      )}
    </div>
  );
}
