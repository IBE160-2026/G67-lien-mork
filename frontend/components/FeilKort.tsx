import Link from "next/link";

/**
 * Feilkortet (DESIGN.md, state-card-error; EXPERIENCE.md, Feil med mulighet for nytt
 * forsøk): ✕, meldingen fra meldinger.ts og én handling. Med `lenke` er handlingen en
 * lenke dit i stedet for en knapp. Uten `lenke` og `vedHandling` vises ingen handling.
 * Med `varsle={false}` har kortet ikke `role="alert"`, for når fokus flyttes til det i
 * stedet (da leses det bare opp én gang).
 */
export function FeilKort({
  melding,
  handling = "Prøv igjen",
  vedHandling,
  lenke,
  id,
  varsle = true,
}: {
  melding: string;
  handling?: string;
  vedHandling?: () => void;
  lenke?: string;
  id?: string;
  varsle?: boolean;
}) {
  const klasser =
    "mt-3 inline-flex min-h-tap cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[18px] text-button text-accent no-underline";
  return (
    <div
      id={id}
      role={varsle ? "alert" : undefined}
      className="rounded-xl border-2 border-gap bg-surface px-5 py-4 text-ink"
    >
      <p className="m-0 flex gap-2">
        <span aria-hidden="true" className="font-black text-gap">
          ✕
        </span>
        <span>{melding}</span>
      </p>
      {lenke ? (
        <Link href={lenke} className={klasser}>
          {handling}
        </Link>
      ) : vedHandling ? (
        <button type="button" onClick={vedHandling} className={klasser}>
          {handling}
        </button>
      ) : null}
    </div>
  );
}
