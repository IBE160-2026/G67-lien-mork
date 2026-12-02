import type { TestparSvar } from "@/lib/api";

const SPRAK: Record<TestparSvar["sprak"], string> = { nb: "Norsk", en: "Engelsk" };

/**
 * Ett testpar på Demo-skjermen: en ekte knapp med fagfelt, stillingstittel og språk.
 * Mens en analyse kjører er alle kortene `aria-disabled`; det valgte viser «Analyserer…».
 */
export function TestparKort({
  id,
  par,
  valgt,
  analyserer,
  opptatt,
  beskrivelse,
  vedValg,
}: {
  id?: string;
  par: Pick<TestparSvar, "id" | "fagfelt" | "stillingstittel" | "sprak">;
  /** Dette paret er det sist valgte. */
  valgt: boolean;
  /** En analyse av dette paret kjører. */
  analyserer: boolean;
  /** En analyse (av hvilket som helst par) kjører. */
  opptatt: boolean;
  /** Id til fremdrifts- eller feilkortet under, når det finnes. */
  beskrivelse?: string;
  vedValg: () => void;
}) {
  return (
    <button
      id={id}
      type="button"
      aria-disabled={opptatt || undefined}
      aria-describedby={beskrivelse}
      data-valgt={valgt || undefined}
      onClick={() => {
        if (!opptatt) vedValg();
      }}
      className="flex min-h-tap w-full cursor-pointer flex-col items-start gap-1 rounded-lg border-2 border-line-strong bg-surface px-5 py-4 text-left text-ink hover:border-accent aria-disabled:cursor-default data-valgt:border-accent"
    >
      <span className="flex w-full flex-wrap items-center justify-between gap-2">
        <span className="text-item-title">{par.fagfelt}</span>
        <span className="rounded-full border-2 border-line-strong px-3 py-[2px] text-status-label whitespace-nowrap">
          {SPRAK[par.sprak]}
        </span>
      </span>
      <span lang={par.sprak === "en" ? "en" : undefined} className="font-semibold text-ink-muted [overflow-wrap:anywhere]">
        {par.stillingstittel}
      </span>
      <span className="mt-1 text-button text-accent">{analyserer ? "Analyserer…" : "Analyser"}</span>
    </button>
  );
}
