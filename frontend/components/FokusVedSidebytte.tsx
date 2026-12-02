"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";

/**
 * Flytter fokus til sidens `h1` ved sidebytte på klienten (EXPERIENCE.md,
 * Interaction Primitives: Fokus). Første innlasting rører ikke fokus.
 */
export function FokusVedSidebytte() {
  const sti = usePathname();
  const forrigeSti = useRef(sti);

  useEffect(() => {
    if (forrigeSti.current === sti) return;
    forrigeSti.current = sti;
    const overskrift = document.querySelector<HTMLElement>("#innhold h1");
    if (!overskrift) return;
    if (!overskrift.hasAttribute("tabindex")) overskrift.setAttribute("tabindex", "-1");
    overskrift.focus();
  }, [sti]);

  return null;
}
