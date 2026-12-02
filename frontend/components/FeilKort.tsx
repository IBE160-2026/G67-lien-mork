/**
 * Feilkortet (DESIGN.md, state-card-error; EXPERIENCE.md, Feil med mulighet for nytt
 * forsøk): ✕, meldingen fra meldinger.ts og én handling.
 */
export function FeilKort({
  melding,
  handling = "Prøv igjen",
  vedHandling,
  id,
}: {
  melding: string;
  handling?: string;
  vedHandling: () => void;
  id?: string;
}) {
  return (
    <div
      id={id}
      role="alert"
      className="rounded-xl border-2 border-gap bg-surface px-5 py-4 text-ink"
    >
      <p className="m-0 flex gap-2">
        <span aria-hidden="true" className="font-black text-gap">
          ✕
        </span>
        <span>{melding}</span>
      </p>
      <button
        type="button"
        onClick={vedHandling}
        className="mt-3 inline-flex min-h-tap cursor-pointer items-center justify-center rounded-full border-2 border-accent bg-surface px-[18px] text-button text-accent"
      >
        {handling}
      </button>
    </div>
  );
}
