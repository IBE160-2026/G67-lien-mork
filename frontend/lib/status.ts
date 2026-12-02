// Henter appens modus fra GET /api/status (AD-2: relativ sti, bare fra klientkomponenter).
// Bare `demomodus` leses her. Typen kommer fra de genererte API-typene (AD-16).
import type { components } from "./api-typer";

export type StatusSvar = components["schemas"]["StatusSvar"];

export type Status = Pick<StatusSvar, "demomodus">;

/** Status fra API-et, eller null hvis kallet feiler eller svaret ikke er som ventet. */
export async function hentStatus(signal?: AbortSignal): Promise<Status | null> {
  try {
    const svar = await fetch("/api/status", { signal, headers: { Accept: "application/json" } });
    if (!svar.ok) return null;
    const kropp: unknown = await svar.json();
    if (
      typeof kropp === "object" &&
      kropp !== null &&
      typeof (kropp as Record<string, unknown>).demomodus === "boolean"
    ) {
      return { demomodus: (kropp as Status).demomodus };
    }
    return null;
  } catch {
    return null;
  }
}
