// Henter appens modus fra GET /api/status (AD-2: relativ sti, bare fra klientkomponenter).
// Bare `demomodus` og `modell` leses her. Typen kommer fra de genererte API-typene (AD-16).
import type { components } from "./api-typer";
import { fetchMedNyeForsok, type ForsokValg } from "./nyeForsok";

export type StatusSvar = components["schemas"]["StatusSvar"];

/** Modusen, og modellnavnet når API-et oppgir det (brukes i KI-informasjonen, FR-11). */
export type Status = Pick<StatusSvar, "demomodus"> & { modell: string | null };

/** Visningsnavn for modellene vi kjenner; andre vises med `modellNavn`s generelle regel. */
const MODELLNAVN: Record<string, string> = {
  "claude-haiku-5-5": "Claude Haiku 5.5",
};

/**
 * Modellnavnet slik det vises for studenten: `claude-haiku-5-5` → «Claude Haiku 5.5».
 * Ukjente navn får store forbokstaver i ordene og punktum mellom versjonstallene.
 */
export function modellNavn(modell: string): string {
  if (Object.hasOwn(MODELLNAVN, modell)) return MODELLNAVN[modell];
  const deler = modell.split("-").filter(Boolean);
  const ord = deler.filter((d) => !/^\d+$/.test(d)).map((d) => d[0].toUpperCase() + d.slice(1));
  const versjon = deler.filter((d) => /^\d+$/.test(d)).join(".");
  return [...ord, versjon].filter(Boolean).join(" ") || modell;
}

/**
 * Status fra API-et, eller null hvis kallet feiler eller svaret ikke er som ventet.
 * Nettverksfeil og 5xx prøves på nytt (backend kan starte etter frontend).
 */
export async function hentStatus(signal?: AbortSignal, valg?: ForsokValg): Promise<Status | null> {
  try {
    const svar = await fetchMedNyeForsok(
      "/api/status",
      { signal, headers: { Accept: "application/json" } },
      valg,
    );
    if (!svar.ok) return null;
    const kropp: unknown = await svar.json();
    if (
      typeof kropp === "object" &&
      kropp !== null &&
      typeof (kropp as Record<string, unknown>).demomodus === "boolean"
    ) {
      const { demomodus, modell } = kropp as Record<string, unknown>;
      return {
        demomodus: demomodus as boolean,
        modell: typeof modell === "string" && modell ? modell : null,
      };
    }
    return null;
  } catch {
    return null;
  }
}
