"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { LagreDialog } from "@/components/LagreDialog";
import { lagringForKonto, useAnalyse } from "@/lib/AnalyseKontekst";
import { lagreAnalyse, lagreForesporsel, oppdaterAnalyse } from "@/lib/api";
import { useKonto } from "@/lib/KontoKontekst";
import { loggInnSti, naavaerendeSti } from "@/lib/konto";
import type { Feil } from "@/lib/meldinger";

/** Hvor lenge «Lagret som «…»» vises (EXPERIENCE.md, State Patterns: Lagring). */
export const LAGRET_VARIGHET_MS = 3000;

/** Etiketten på knappen før vi vet hvem som er innlogget. */
export const LASTER_ETIKETT = "Laster…";

export function lagretSomTekst(navn: string): string {
  return `Lagret som «${navn}»`;
}

const NAVN_TOMT: Feil = { kode: "UGYLDIG_FORESPORSEL", felt: "navn", detaljer: { grunn: "tom" } };

/**
 * «Lagre» på Resultat og Forbedre (FR-19; EXPERIENCE.md, Navn-ved-lagring og Lagring).
 *
 * Utlogget: klientnavigasjon til Logg inn med `?neste=` tilbake hit, så økten beholdes
 * (AD-9). Innlogget: dialogen med navnet forhåndsutfylt med stillingstittelen. Etter
 * lagring får økten `analyse_id` og `lagret_cv_id` for kontoen som lagret (`lagret`), og
 * «Lagret som «…»» vises i 3 sekunder i et `aria-live`-område.
 *
 * Har økten `analyse_id` for den innloggede kontoen, lagres det over samme rad med `PUT`;
 * id-er fra en annen konto (utlogging og ny innlogging i samme økt) brukes aldri. Er den
 * lagrede raden borte (`IKKE_FUNNET`), lagres en ny; feiler også det, glemmes `analyse_id`.
 * Svarer tjeneren `IKKE_INNLOGGET` (utløpt økt), regnes studenten som utlogget og sendes til
 * Logg inn. Endres CV-en eller annonsen mens kallet går, får økten ingen id-er fra det.
 *
 * Før vi vet hvem som er innlogget, og mens `opptatt` er satt (f.eks. en generering i trinn
 * 2), er knappen avslått (`aria-disabled`) med en forklaring. Forespørselen bygges bare av
 * økten; tjeneren regner selv.
 *
 * `children` står til venstre på samme rad som knappen; bekreftelsen står på en egen linje
 * under raden, så knappen ikke flytter seg når den vises.
 */
export function LagreKnapp({
  children,
  className,
  opptatt = null,
}: {
  children?: ReactNode;
  className?: string;
  /** Grunnen til at det ikke kan lagres akkurat nå, eller null. */
  opptatt?: string | null;
}) {
  const router = useRouter();
  const { tilstand, send } = useAnalyse();
  const { konto, lastet, settKonto } = useKonto();
  const [apen, setApen] = useState(false);
  const [navn, setNavn] = useState("");
  const [feil, setFeil] = useState<Feil | null>(null);
  const [lagrer, setLagrer] = useState(false);
  const [melding, setMelding] = useState("");
  const knapp = useRef<HTMLButtonElement>(null);
  const tidtaker = useRef<ReturnType<typeof setTimeout> | null>(null);
  const avbryt = useRef<AbortController | null>(null);
  // Økten slik den er nå, for å se om den er endret mens et kall går.
  const naaTilstand = useRef(tilstand);

  useEffect(() => {
    naaTilstand.current = tilstand;
  }, [tilstand]);

  useEffect(
    () => () => {
      if (tidtaker.current) clearTimeout(tidtaker.current);
      avbryt.current?.abort();
    },
    [],
  );

  const resultat = tilstand.resultat;

  const fokusTilbake = useRef(false);

  const lukk = useCallback(() => {
    setApen(false);
    setFeil(null);
    fokusTilbake.current = true;
  }, []);

  // Fokus tilbake til utløseren (EXPERIENCE.md, Fokus) først når dialogen er fjernet:
  // mens den modale dialogen finnes, er knappen bak den inert og kan ikke få fokus.
  useEffect(() => {
    if (apen || !fokusTilbake.current) return;
    fokusTilbake.current = false;
    knapp.current?.focus();
  }, [apen]);

  if (!resultat) return null;

  const avslatt = !lastet || opptatt !== null;
  const grunnId = "lagre-grunn";

  function apne() {
    if (avslatt || !resultat) return;
    if (!konto) {
      router.push(loggInnSti(naavaerendeSti()));
      return;
    }
    setNavn(resultat.stillingstittel);
    setFeil(null);
    setApen(true);
  }

  async function lagre() {
    if (lagrer || !resultat || !konto) return;
    if (navn.trim() === "") {
      setFeil(NAVN_TOMT);
      return;
    }
    setLagrer(true);
    setFeil(null);
    const kontroll = new AbortController();
    avbryt.current = kontroll;
    // Øyeblikksbilde av økten før kallet.
    const for_ = { cv: tilstand.cv, annonse: tilstand.annonse, resultat };
    const forrige = lagringForKonto(tilstand, konto.epost);
    const body = lagreForesporsel(navn, resultat, tilstand.trinn2, forrige.lagret_cv_id);
    let svar = forrige.analyse_id
      ? await oppdaterAnalyse(forrige.analyse_id, body, kontroll.signal)
      : await lagreAnalyse(body, kontroll.signal);
    let glemt = false;
    if (!svar.ok && forrige.analyse_id && svar.feil.some((f) => f.kode === "IKKE_FUNNET")) {
      // Den lagrede analysen er borte (f.eks. slettet): lagre en ny.
      glemt = true;
      svar = await lagreAnalyse(body, kontroll.signal);
    }
    if (kontroll.signal.aborted) return;
    setLagrer(false);

    const naa = naaTilstand.current;
    const uendret = naa.cv === for_.cv && naa.annonse === for_.annonse && naa.resultat === for_.resultat;

    if (svar.ok) {
      if (uendret) {
        send({
          type: "lagret",
          analyse_id: svar.data.id,
          lagret_cv_id: svar.data.lagret_cv_id,
          konto: konto.epost,
        });
      }
      lukk();
      if (tidtaker.current) clearTimeout(tidtaker.current);
      setMelding(lagretSomTekst(svar.data.navn));
      tidtaker.current = setTimeout(() => setMelding(""), LAGRET_VARIGHET_MS);
      return;
    }
    // Den gamle id-en finnes ikke lenger; neste lagring skal ikke prøve den igjen.
    if (glemt && uendret) send({ type: "lagring_glemt" });
    if (svar.feil.some((f) => f.kode === "IKKE_INNLOGGET")) {
      settKonto(null);
      setApen(false);
      router.push(loggInnSti(naavaerendeSti()));
      return;
    }
    setFeil(svar.feil.find((f) => f.felt === "navn") ?? svar.feil[0]);
  }

  return (
    <div className={className}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        {children}
        <button
          ref={knapp}
          type="button"
          onClick={apne}
          aria-disabled={avslatt || undefined}
          aria-busy={!lastet || undefined}
          aria-describedby={opptatt ? grunnId : undefined}
          aria-haspopup={konto ? "dialog" : undefined}
          className="ml-auto inline-flex min-h-knapp cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[22px] text-button text-accent aria-disabled:cursor-default"
        >
          {lastet ? "Lagre" : LASTER_ETIKETT}
        </button>
      </div>
      {opptatt && (
        <p id={grunnId} className="m-0 mt-2 text-right text-note text-ink-muted">
          {opptatt}
        </p>
      )}
      {/* Alltid i DOM-en, så skjermlesere melder teksten når den settes inn. */}
      <p
        role="status"
        aria-live="polite"
        className={`m-0 text-right text-lead text-ink [overflow-wrap:anywhere] ${melding ? "mt-2" : ""}`}
      >
        {melding}
      </p>
      {apen && (
        <LagreDialog
          navn={navn}
          vedEndring={(verdi) => {
            setNavn(verdi);
            if (feil?.felt === "navn") setFeil(null);
          }}
          feil={feil}
          lagrer={lagrer}
          vedLagre={() => void lagre()}
          vedAvbryt={lukk}
        />
      )}
    </div>
  );
}
