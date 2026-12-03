"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState, type FormEvent, type MouseEvent } from "react";
import { FeilKort } from "@/components/FeilKort";
import { LinjeFelt } from "@/components/LinjeFelt";
import { postKonto } from "@/lib/api";
import {
  NESTE_PARAMETER,
  SAMTYKKE_AVKRYSNING,
  SAMTYKKE_OVERSKRIFT,
  SAMTYKKE_TEKST,
  etterRegistrering,
  loggInnSti,
} from "@/lib/konto";
import { meldingFor, type Feil } from "@/lib/meldinger";
import { LOGG_INN_STI } from "@/lib/stier";

type Skjemafelt = "epost" | "passord" | "samtykke";
const LENKE_KLASSER = "font-extrabold text-accent no-underline hover:underline focus-visible:underline";
const REKKEFOLGE: readonly Skjemafelt[] = ["epost", "passord", "samtykke"];

/** Feltet en feil hører til; `null` betyr feilkortet over knappen. */
function feltFor(feil: Feil): Skjemafelt | null {
  if (feil.kode === "SAMTYKKE_MANGLER") return "samtykke";
  if (feil.felt === "epost" && (feil.kode === "UGYLDIG_FORESPORSEL" || feil.kode === "EPOST_I_BRUK")) {
    return "epost";
  }
  if (feil.felt === "passord" && feil.kode === "UGYLDIG_FORESPORSEL") return "passord";
  return null;
}

/**
 * Registrer (FR-17, EXPERIENCE.md: Registrer / logg inn; State Patterns: Feil i skjema).
 *
 * Kontoen opprettes bare med samtykke: blokken «Dette lagrer vi» står over avkrysningen.
 * Tomme felt og manglende samtykke sendes ikke; feilene vises under feltene. Alt annet avgjør tjeneren, og feil
 * med felt vises under feltet (samtykket under avkrysningen); andre i feilkortet med
 * «Prøv igjen». Flere feil får en oppsummering øverst, og fokus går til første felt med
 * feil. Etter registrering navigeres det på klienten til Logg inn med en bekreftelse;
 * ingen full sideinnlasting, så økten i `AnalyseKontekst` beholdes (AD-9). E-post og
 * passord ligger bare i komponentens tilstand, aldri i nettleserlagring.
 */
export default function Registrer() {
  const router = useRouter();
  const [epost, setEpost] = useState("");
  const [passord, setPassord] = useState("");
  const [samtykke, setSamtykke] = useState(false);
  const [feil, setFeil] = useState<Feil[]>([]);
  const [sender, setSender] = useState(false);
  const senderRef = useRef(false);
  const avbryt = useRef<AbortController | null>(null);
  const [forsok, setForsok] = useState(0);
  const epostRef = useRef<HTMLInputElement>(null);
  const passordRef = useRef<HTMLInputElement>(null);
  const samtykkeRef = useRef<HTMLInputElement>(null);
  const fokuser = (navn: Skjemafelt) =>
    (navn === "epost" ? epostRef : navn === "passord" ? passordRef : samtykkeRef).current?.focus();
  const kortRef = useRef<HTMLDivElement>(null);

  const feltfeil = (navn: Skjemafelt): Feil | null => feil.find((f) => feltFor(f) === navn) ?? null;
  const tekstFor = (navn: Skjemafelt): string | null => {
    const f = feltfeil(navn);
    return f ? meldingFor(f) : null;
  };
  const kortFeil = feil.find((f) => feltFor(f) === null) ?? null;
  const alleFeltfeil = REKKEFOLGE.map((navn) => ({ navn, melding: tekstFor(navn) })).filter(
    (f): f is { navn: Skjemafelt; melding: string } => f.melding !== null,
  );

  // Nye feil: fokus til første felt med feil, ellers til feilkortet.
  useEffect(() => {
    if (forsok === 0 || feil.length === 0) return;
    const forste = REKKEFOLGE.find((navn) => feil.some((f) => feltFor(f) === navn));
    if (forste) fokuser(forste);
    else kortRef.current?.scrollIntoView({ block: "nearest" });
    // Bare en ny innsending skal flytte fokus.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [forsok]);

  // Avbryter et kall som fortsatt går når siden forlates.
  useEffect(() => () => avbryt.current?.abort(), []);

  async function opprett() {
    // Ref, ikke tilstand: Enter og klikk rett etter hverandre ser begge samme verdi før ny opptegning.
    if (senderRef.current) return;
    const mangler: Feil[] = [];
    if (epost.trim() === "") mangler.push({ kode: "UGYLDIG_FORESPORSEL", felt: "epost", detaljer: { grunn: "tom" } });
    if (passord === "") mangler.push({ kode: "UGYLDIG_FORESPORSEL", felt: "passord", detaljer: { grunn: "for_kort" } });
    if (!samtykke) mangler.push({ kode: "SAMTYKKE_MANGLER", felt: null, detaljer: null });
    if (mangler.length > 0) {
      setFeil(mangler);
      setForsok((n) => n + 1);
      return;
    }
    senderRef.current = true;
    setSender(true);
    const kontroll = new AbortController();
    avbryt.current = kontroll;
    const svar = await postKonto({ epost, passord, samtykke }, kontroll.signal);
    if (kontroll.signal.aborted) return;
    if (svar.ok) {
      // `?neste=` følger med til Logg inn; leses her, så skjemaet kan tegnes på tjeneren.
      router.push(etterRegistrering(new URLSearchParams(window.location.search).get(NESTE_PARAMETER)));
      return;
    }
    senderRef.current = false;
    setSender(false);
    setFeil(svar.feil);
    setForsok((n) => n + 1);
  }

  function vedInnsending(e: FormEvent) {
    e.preventDefault();
    void opprett();
  }

  /** Endring i et felt fjerner feilen for det feltet (og feilkortet). */
  function fjernFeil(navn: Skjemafelt) {
    setFeil((naa) => naa.filter((f) => feltFor(f) !== navn && feltFor(f) !== null));
  }

  function tilFelt(e: MouseEvent, navn: Skjemafelt) {
    e.preventDefault();
    fokuser(navn);
  }

  const samtykkeFeil = tekstFor("samtykke");

  return (
    <>
      <h1 className="mt-2 mb-2 text-display-mobil @bred:text-display">Opprett konto</h1>
      <form noValidate onSubmit={vedInnsending} className="mt-4 flex flex-col gap-4">
        {alleFeltfeil.length > 1 && (
          <div role="alert" className="rounded-xl border-2 border-gap bg-surface px-5 py-4 text-ink">
            {alleFeltfeil.map(({ navn, melding }, i) => (
              <p key={navn} className={"m-0 flex gap-2" + (i > 0 ? " mt-2" : "")}>
                <span aria-hidden="true" className="font-black text-gap">
                  ✕
                </span>
                <a href={`#${navn}`} onClick={(e) => tilFelt(e, navn)} className="font-extrabold text-accent">
                  {melding}
                </a>
              </p>
            ))}
          </div>
        )}

        <section className="flex flex-col gap-5 rounded-xl border-2 border-line bg-surface p-5 @bred:rounded-card @bred:p-6">
          <LinjeFelt
            ref={epostRef}
            id="epost"
            etikett="E-post"
            type="email"
            autoComplete="email"
            verdi={epost}
            skrivebeskyttet={sender}
            feil={tekstFor("epost")}
            vedEndring={(verdi) => {
              setEpost(verdi);
              fjernFeil("epost");
            }}
          />
          <LinjeFelt
            ref={passordRef}
            id="passord"
            etikett="Passord"
            type="password"
            autoComplete="new-password"
            hjelp="Minst 8 tegn."
            verdi={passord}
            skrivebeskyttet={sender}
            feil={tekstFor("passord")}
            vedEndring={(verdi) => {
              setPassord(verdi);
              fjernFeil("passord");
            }}
          />
        </section>

        <section
          aria-labelledby="samtykke-overskrift"
          className={
            "rounded-xl border-2 bg-surface p-5 @bred:rounded-card @bred:p-6 " +
            (samtykkeFeil ? "border-gap" : "border-line")
          }
        >
          <h2 id="samtykke-overskrift" className="m-0 text-group-title">
            {SAMTYKKE_OVERSKRIFT}
          </h2>
          <p id="samtykke-tekst" className="mt-2 mb-0">
            {SAMTYKKE_TEKST}
          </p>
          <label className="mt-3 flex min-h-tap cursor-pointer items-center gap-3 font-extrabold">
            <input
              ref={samtykkeRef}
              id="samtykke"
              type="checkbox"
              checked={samtykke}
              disabled={sender}
              aria-invalid={samtykkeFeil ? true : undefined}
              aria-describedby={"samtykke-tekst" + (samtykkeFeil ? " samtykke-feil" : "")}
              onChange={(e) => {
                setSamtykke(e.target.checked);
                fjernFeil("samtykke");
              }}
              className="size-[22px] shrink-0 accent-accent"
            />
            <span>{SAMTYKKE_AVKRYSNING}</span>
          </label>
          {samtykkeFeil && (
            <p id="samtykke-feil" className="m-0 mt-2 flex items-start gap-2 text-[0.875rem] font-extrabold text-gap">
              <span aria-hidden="true">✕</span>
              <span>{samtykkeFeil}</span>
            </p>
          )}
        </section>

        {kortFeil && (
          <div ref={kortRef}>
            <FeilKort id="registrer-tilstand" melding={meldingFor(kortFeil)} vedHandling={() => void opprett()} />
          </div>
        )}

        <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
          <button
            type="submit"
            aria-disabled={sender || undefined}
            className="inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-accent px-[22px] text-button text-on-accent aria-disabled:cursor-default"
          >
            {sender ? "Oppretter konto…" : "Opprett konto"}
          </button>
          <p className="m-0">
            Har du konto?{" "}
            <Suspense
              fallback={
                <Link href={LOGG_INN_STI} className={LENKE_KLASSER}>
                  Logg inn
                </Link>
              }
            >
              <LoggInnLenke />
            </Suspense>
          </p>
        </div>
      </form>
    </>
  );
}

/** «Logg inn», som tar `?neste=` med seg tilbake. */
function LoggInnLenke() {
  const neste = useSearchParams().get(NESTE_PARAMETER);
  return (
    <Link href={loggInnSti(neste)} className={LENKE_KLASSER}>
      Logg inn
    </Link>
  );
}
