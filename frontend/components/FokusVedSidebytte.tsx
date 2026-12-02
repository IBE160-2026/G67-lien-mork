"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

/**
 * Flytter fokus til sidens `h1` ved sidebytte på klienten og melder overskriften i
 * et `aria-live="polite"`-område (EXPERIENCE.md, Interaction Primitives: Fokus, og
 * Lasting med fremdrift). Første innlasting rører ikke fokus.
 */
export function FokusVedSidebytte() {
  const sti = usePathname();
  const forrigeSti = useRef(sti);
  const melding = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (forrigeSti.current === sti) return;
    forrigeSti.current = sti;
    const overskrift = document.querySelector<HTMLElement>("#innhold h1");
    if (!overskrift) return;
    if (!overskrift.hasAttribute("tabindex")) overskrift.setAttribute("tabindex", "-1");
    overskrift.focus();
    // Området finnes fra før, så endringen i teksten blir lest opp.
    if (melding.current) melding.current.textContent = overskrift.textContent ?? "";
  }, [sti]);

  return <div ref={melding} aria-live="polite" className="sr-only" data-testid="sidebytte-melding" />;
}
