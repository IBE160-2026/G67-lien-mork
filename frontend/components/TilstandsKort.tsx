import type { ReactNode } from "react";

/**
 * Tilstandskort (DESIGN.md, state-card og state-card-success): «ingen gap» og senere
 * «ny score». Suksess er grønt med ✓; ikonet er dekor, teksten bærer budskapet.
 */
export function TilstandsKort({
  variant = "noytral",
  children,
}: {
  variant?: "noytral" | "suksess";
  children: ReactNode;
}) {
  const farger =
    variant === "suksess" ? "border-hit bg-hit-bg text-hit" : "border-line-strong bg-surface text-ink";
  return <div className={`rounded-xl border-2 px-5 py-4 ${farger}`}>{children}</div>;
}
