"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { TilstandsKort } from "@/components/TilstandsKort";
import { KONTO_OPPRETTET, NY_KONTO_PARAMETER } from "@/lib/konto";
import { LOGG_INN_STI, REGISTRER_STI } from "@/lib/stier";

const OVERSKRIFT_KLASSER = "mt-2 mb-2 text-display-mobil @bred:text-display";

/**
 * Logg inn (FR-18). Story 4.1 har bare overskriften, bekreftelsen etter registrering og
 * lenken «Opprett konto»; selve innloggingen kommer i story 4.2.
 */
export default function LoggInn() {
  return (
    <>
      <h1 className={OVERSKRIFT_KLASSER}>Logg inn</h1>
      <Suspense fallback={null}>
        <Bekreftelse />
      </Suspense>
      <p className="mt-4 mb-0">
        Har du ikke konto?{" "}
        <Link
          href={REGISTRER_STI}
          className="font-extrabold text-accent no-underline hover:underline focus-visible:underline"
        >
          Opprett konto
        </Link>
      </p>
    </>
  );
}

/**
 * Bekreftelsen etter registrering. Teksten settes etter første opptegning, i et
 * `role="status"`-område som finnes fra før, så den leses opp. Parameteret fjernes med
 * `router.replace`, så bekreftelsen ikke kommer igjen ved ny innlasting; teksten beholdes
 * i komponentens tilstand.
 */
function Bekreftelse() {
  const ny = useSearchParams().get(NY_KONTO_PARAMETER) === "1";
  const router = useRouter();
  const [vis, setVis] = useState(false);

  useEffect(() => {
    if (!ny) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- teksten skal komme etter første opptegning
    setVis(true);
    router.replace(LOGG_INN_STI, { scroll: false });
  }, [ny, router]);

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
