// Tekster og stier for konto (FR-17, EXPERIENCE.md, Voice and Tone: Samtykke ved registrering).
import { LOGG_INN_STI } from "./stier";

export const SAMTYKKE_OVERSKRIFT = "Dette lagrer vi";
export const SAMTYKKE_TEKST =
  "CV-er, stillingsannonser og resultater lagres kryptert, til du selv sletter dem. " +
  "Når du ber om forslag, sendes teksten til språkmodellen. " +
  "Du kan se alt som er lagret og slette det når som helst.";
export const SAMTYKKE_AVKRYSNING = "Jeg har lest dette og samtykker.";

/** Bekreftelsen på Logg inn etter registrering. */
export const KONTO_OPPRETTET = "Kontoen er opprettet. Logg inn.";

/** Parameteret som ber Logg inn vise bekreftelsen (ingen nettleserlagring, AD-9). */
export const NY_KONTO_PARAMETER = "ny";

/** Stien til Logg inn etter vellykket registrering. */
export const ETTER_REGISTRERING = `${LOGG_INN_STI}?${NY_KONTO_PARAMETER}=1`;
