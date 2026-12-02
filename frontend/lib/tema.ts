// Temavalg (EXPERIENCE.md, Foundation): «Følg enheten», «Lys» eller «Mørk».
// Valget huskes bare i nettleseren, i localStorage under én nøkkel. «Følg enheten»
// fjerner overstyringen. All tilgang til lageret er pakket i try/catch, fordi
// localStorage kan mangle eller kaste (privat modus, blokkerte nettstedsdata).

export type Tema = "enhet" | "lys" | "mork";

export const TEMAER: readonly Tema[] = ["enhet", "lys", "mork"];

export const TEMA_NOKKEL = "seksti-sju-tema";

/** Hendelsen som sendes på `window` når temaet endres i denne fanen. */
export const TEMA_HENDELSE = "seksti-sju-tema-endret";

/** Verdien av `data-theme` på `<html>` for hvert overstyrte tema. */
const DATA_THEME: Record<Exclude<Tema, "enhet">, "light" | "dark"> = {
  lys: "light",
  mork: "dark",
};

type Lager = Pick<Storage, "getItem" | "setItem" | "removeItem">;
type Rot = Pick<Element, "setAttribute" | "removeAttribute">;

/** localStorage, eller null hvis det ikke finnes eller ikke kan brukes. */
export function hentLager(): Lager | null {
  try {
    return typeof window === "undefined" ? null : window.localStorage;
  } catch {
    return null;
  }
}

function erOverstyring(verdi: unknown): verdi is Exclude<Tema, "enhet"> {
  return verdi === "lys" || verdi === "mork";
}

/** Lagret tema; «enhet» når ingenting (gyldig) er lagret eller lageret feiler. */
export function lesTema(lager: Lager | null = hentLager()): Tema {
  if (!lager) return "enhet";
  try {
    const verdi = lager.getItem(TEMA_NOKKEL);
    return erOverstyring(verdi) ? verdi : "enhet";
  } catch {
    return "enhet";
  }
}

/** Lagrer valget. «enhet» fjerner nøkkelen. Feil i lageret svelges. */
export function lagreTema(tema: Tema, lager: Lager | null = hentLager()): void {
  if (!lager) return;
  try {
    if (erOverstyring(tema)) {
      lager.setItem(TEMA_NOKKEL, tema);
    } else {
      lager.removeItem(TEMA_NOKKEL);
    }
  } catch {
    // Valget gjelder da bare til siden lastes på nytt.
  }
}

/** Setter eller fjerner `data-theme` på rotelementet. */
export function brukTema(tema: Tema, rot: Rot | null = hentRot()): void {
  if (!rot) return;
  if (erOverstyring(tema)) {
    rot.setAttribute("data-theme", DATA_THEME[tema]);
  } else {
    rot.removeAttribute("data-theme");
  }
}

function hentRot(): Rot | null {
  return typeof document === "undefined" ? null : document.documentElement;
}

/** Lagrer, tar i bruk og varsler andre komponenter i fanen om nytt tema. */
export function velgTema(tema: Tema): void {
  lagreTema(tema);
  brukTema(tema);
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(TEMA_HENDELSE));
  }
}

/** Abonnerer på temaendringer, både i denne fanen og i andre faner (storage). */
export function abonnerPaTema(varsle: () => void): () => void {
  const vedLagring = (hendelse: StorageEvent) => {
    if (hendelse.key === null || hendelse.key === TEMA_NOKKEL) {
      brukTema(lesTema());
      varsle();
    }
  };
  window.addEventListener(TEMA_HENDELSE, varsle);
  window.addEventListener("storage", vedLagring);
  return () => {
    window.removeEventListener(TEMA_HENDELSE, varsle);
    window.removeEventListener("storage", vedLagring);
  };
}

/**
 * Inline-skript i `<head>` som setter `data-theme` før første opptegning, så det
 * ikke blinker i feil tema. Gjør det samme som `brukTema(lesTema())`.
 */
export const TEMA_SKRIPT =
  "(function(){try{" +
  `var t=window.localStorage.getItem(${JSON.stringify(TEMA_NOKKEL)});` +
  `var a=${JSON.stringify(DATA_THEME)};` +
  'if(Object.prototype.hasOwnProperty.call(a,t))document.documentElement.setAttribute("data-theme",a[t]);' +
  "}catch(e){}})();";
