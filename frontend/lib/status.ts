// Henter appens modus fra GET /api/status (AD-2: relativ sti, bare fra klientkomponenter).
// Bare `demomodus` leses her. Når genererte API-typer kommer (story 1.6), byttes
// typen under ut med den genererte, og resten av appen trenger ikke endres.

export interface Status {
  demomodus: boolean;
}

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
      return { demomodus: (kropp as { demomodus: boolean }).demomodus };
    }
    return null;
  } catch {
    return null;
  }
}
