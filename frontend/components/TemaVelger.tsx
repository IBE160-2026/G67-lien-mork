"use client";

import { useLayoutEffect, useSyncExternalStore } from "react";
import { abonnerPaTema, brukTema, lesTema, velgTema, type Tema } from "@/lib/tema";

const VALG: { tema: Tema; etikett: string }[] = [
  { tema: "enhet", etikett: "Følg enheten" },
  { tema: "lys", etikett: "Lys" },
  { tema: "mork", etikett: "Mørk" },
];

const lesTemaPaServer = (): Tema => "enhet";

/** Radiogruppen «Utseende» i menyen: Følg enheten, Lys, Mørk. */
export function TemaVelger() {
  const valgt = useSyncExternalStore(abonnerPaTema, () => lesTema(), lesTemaPaServer);

  // Inline-skriptet i <head> setter temaet før første opptegning. I utvikling
  // nullstiller React attributtene på <html> ved Strict Mode-remontering, så vi
  // setter det på nytt her. I produksjon gjør dette ingen forskjell.
  useLayoutEffect(() => {
    brukTema(lesTema());
  }, []);

  return (
    <fieldset className="m-0 min-w-0 border-0 p-0">
      <legend className="p-0 text-note font-black text-ink-muted">Utseende</legend>
      {VALG.map(({ tema, etikett }) => (
        <label
          key={tema}
          className="flex min-h-tap cursor-pointer items-center gap-3 font-bold has-checked:font-black"
        >
          <input
            type="radio"
            name="tema"
            value={tema}
            checked={valgt === tema}
            onChange={() => velgTema(tema)}
            className="size-[22px] accent-accent"
          />
          <span>{etikett}</span>
          {valgt === tema && (
            <span aria-hidden="true" className="ml-auto font-black text-accent">
              ✓
            </span>
          )}
        </label>
      ))}
    </fieldset>
  );
}
