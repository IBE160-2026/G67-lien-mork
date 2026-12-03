// Nye forsøk for GET-kall ved oppstart. Ved `npm run dev` kan frontend være klar før
// backend; da feiler de første kallene med nettverksfeil eller 5xx fra videresendingen.
// Brukes bare for lesekall uten sideeffekter (status og testpar), aldri for analysen.

export const ANTALL_FORSOK = 10;
export const PAUSE_MS = 1000;

export interface ForsokValg {
  forsok?: number;
  pauseMs?: number;
}

function vent(ms: number, signal?: AbortSignal | null): Promise<void> {
  return new Promise((løs, avvis) => {
    if (signal?.aborted) return avvis(signal.reason);
    const tidtaker = setTimeout(() => {
      signal?.removeEventListener("abort", vedAvbrudd);
      løs();
    }, ms);
    function vedAvbrudd() {
      clearTimeout(tidtaker);
      avvis(signal!.reason);
    }
    signal?.addEventListener("abort", vedAvbrudd, { once: true });
  });
}

/**
 * `fetch` som prøver på nytt ved nettverksfeil og 5xx, opptil `forsok` ganger med
 * `pauseMs` mellom. Gir siste svar (også 5xx) eller kaster siste feil. Avbrutt kall
 * prøves ikke på nytt.
 */
export async function fetchMedNyeForsok(
  sti: string,
  init: RequestInit = {},
  { forsok = ANTALL_FORSOK, pauseMs = PAUSE_MS }: ForsokValg = {},
): Promise<Response> {
  for (let n = 1; ; n++) {
    try {
      const svar = await fetch(sti, init);
      if (svar.status < 500 || n >= forsok) return svar;
    } catch (feil) {
      if (init.signal?.aborted || n >= forsok) throw feil;
    }
    await vent(pauseMs, init.signal);
  }
}
